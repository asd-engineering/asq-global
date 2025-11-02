"""
backend.apps.account.stores.verified_phone
"""

import json
from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.account.extractors.protocols import PhoneCodeProtocol
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class VerifiedPhone(Flowable, SQLReadingMixin, AccountMixin):
    """
    DBConnectedProtocol |
    PhoneCodeProtocol | -> (
        VerifiedPhone
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/validate_account_phone.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _verification_code: PhoneCodeProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        cached_data = await cache.get(
            self._phone_code_key(self._verification_code.verification_code)
        )

        if cached_data:
            cached_data = json.loads(cached_data)
            account_phone_number = cached_data.get('phone')
            account = cached_data.get('account') or {}

            if account_phone_number:
                sql_values = self._prepare_sql_values(
                    account, account_phone_number
                )

                try:
                    updated_account_record = await self.run_query(
                        'fetchrow_b', **sql_values
                    )
                except Exception as exc:
                    raise exceptions.RecordUpdatingError(
                        entity=self.__class__.__name__,
                        error_text=str(exc),
                        error_meta={'account_id': account.get('account_id')},
                    ) from exc

                # delete old phone code redis key
                await cache.delete(
                    self._phone_code_key(
                        self._verification_code.verification_code
                    )
                )

                # delete old redis cache
                await cache.delete(
                    self.verification_cache_key('phone', account_phone_number)
                )

                return AccountProtocol(
                    account=AccountModel(**updated_account_record)
                    if updated_account_record
                    else None
                )

            # If no phone number is cache
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Unknown phone number',
            )

        # If no phone code was cached or code is expired
        raise exceptions.JsonBadRequest(
            error_type=exceptions.ErrorTypes.VALIDATION,
            entity=self.__class__.__name__,
            error_key='account.verification_code_incorrect',
            error_text='Code is incorrect or expired',
        )

    @staticmethod
    def _prepare_sql_values(
        account: Dict[str, Any], account_phone_number: str
    ) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(account.get('account_id'), 'int')
        if account.get('is_pending_update', False):
            values = Values(
                phone_verified=funcs.cast(True, 'boolean'),
                phone=funcs.cast(account_phone_number, 'varchar'),
                is_pending_update=funcs.cast(False, 'boolean'),
            )
        else:
            values = Values(
                phone_verified=funcs.cast(True, 'boolean'),
                phone=funcs.cast(None, 'varchar'),
                is_pending_update=funcs.cast(None, 'boolean'),
            )

        return {
            'account_id': account_id,
            'values': values,
        }
