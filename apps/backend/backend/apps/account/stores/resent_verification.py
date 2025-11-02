"""
backend.apps.account.stores.resent_verification
"""

import uuid
from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.extractors.protocols import (
    ExtractedVerificationMethodProtocol,
    ExtractedAccountIdProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.stores.protocols import ResentVerificationProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ResentVerification(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    ExtractedVerificationMethodProtocol |
    ExtractedAccountIdProtocol -> (
        RefreshedAccessToken
    ) -> ResentVerificationProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/specific_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_verification_method_protocol: ExtractedVerificationMethodProtocol

    # States
    _where_clause: str

    async def output(self) -> ResentVerificationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account_id = self._validate()
        sql_values = self._prepare_sql_values(account_id)

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if account is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'account_id': account_id},
                    error_text=f'Account with ID {account_id} can not be found',
                )

        account_data = dict(account)
        login_method = (
            account_data.get('phone')
            if self._extracted_verification_method_protocol.method.value
            == 'phone'
            else account_data.get('email')
        )
        key = self.verification_cache_key(
            self._extracted_verification_method_protocol.method.value,
            login_method,
        )
        func = getattr(
            self,
            f'send_{self._extracted_verification_method_protocol.method.value}_verification',
        )

        cache = self._request.app['redis']
        resend = await self.retry_cached(
            cache, key, func, request=self._request
        )

        if not resend:
            params = {
                'account': account_data,
                'token': uuid.uuid4().hex,
                'request': self._request,
            }
            if (
                self._extracted_verification_method_protocol.method.value
                == 'phone'
            ):
                params['code'] = await self.generate_and_cache_phone_code(
                    cache,
                    phone=login_method,
                    account=account_data,
                )

            await self.run_and_cache(
                cache,
                key,
                func,
                **params,
            )

        return ResentVerificationProtocol(is_verification_resent=True)

    @staticmethod
    def _prepare_sql_values(account_id: int) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('a.account_id') == funcs.cast(account_id, 'int')

        return {
            'where': where_clause,
        }

    def _validate(self) -> int:
        """
        Validate step-component inputs
        """

        account_id = self._extracted_account_id.account_id
        if not account_id:
            account = self._request.get('account')
            if not account:
                raise exceptions.RequestDataError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text='You must be logged in',
                )

            account_id = account.account_id

        return account_id
