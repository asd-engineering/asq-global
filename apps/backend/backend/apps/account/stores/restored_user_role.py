"""
backend.apps.account.stores.restored_user_role
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.stores.protocols import (
    DeletedAuthTokenProtocol,
    AccountProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class RestoredUserRole(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    DeletedAuthTokenProtocol -> (
        RestoredUserRole
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/restored_user_role.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _deleted_auth_token: DeletedAuthTokenProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'account_id': self._deleted_auth_token.account_id},
            ) from exc
        else:
            return AccountProtocol(
                account=dict(account) if account else account
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._deleted_auth_token.account_id, 'int')

        return {
            'account_id': account_id,
        }
