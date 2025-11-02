"""
backend.apps.admin.stores.user_access_token
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.types import UserRoleStates
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _UserAccessToken(Flowable, AccountMixin, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol -> (
        _UserAccessToken
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/specific_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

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
                    error_meta={
                        'account_id': self._extracted_account_id.account_id
                    },
                )

            cache = self._request.app['redis']
            account_with_tokens = await self._account_with_tokens(
                cache, dict(account)
            )
            return AccountProtocol(account=AccountModel(**account_with_tokens))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()

    def _validate(self):
        """
        Validate step-component inputs
        """

        raise NotImplementedError()


class VendorAccessToken(_UserAccessToken):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol -> (
        VendorAccessToken
    ) -> AccountProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('aor.account_id') == funcs.cast(
            self._extracted_account_id.account_id, 'int'
        )

        return {
            'where': where_clause,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._extracted_account_id.account_id:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Account ID is not provided',
            )


class CustomerAccessToken(_UserAccessToken):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol -> (
        CustomerAccessToken
    ) -> AccountProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('a.account_id')
            == funcs.cast(self._extracted_account_id.account_id, 'int'),
            V('aor.account_id').is_(V('null')),
            V('a.account_state')
            == funcs.cast(UserRoleStates.BOOKER.value, 'accountstates'),
        )

        return {
            'where': where_clause,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._extracted_account_id.account_id:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Account ID is not provided',
            )
