"""
backend.apps.account.stores.deleted_account
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import (
    AccountProtocol,
    DeletedAuthTokenProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedAccount(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    DeletedAuthTokenProtocol -> (
        DeletedAccount
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/deleted_account.sql'

    # Inputs
    _auth_token: DeletedAuthTokenProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request['account']
        # Only allow deletion for the BOOKERS
        if account.organisation_id:
            return AccountProtocol(account=None)

        sql_values = self._prepare_sql_values()

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                error_type=exceptions.ErrorTypes.GENERAL,
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'account_id': account.account_id},
            ) from exc
        else:
            return AccountProtocol(
                account=dict(account) if account else account
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request['account']
        account_id = funcs.cast(account.account_id, 'int4')

        return {
            'account_id': account_id,
        }
