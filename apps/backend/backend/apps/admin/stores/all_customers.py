"""
backend.apps.admin.stores.all_customers
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.account.types import UserRoleStates
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllCustomers(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllCustomers
    ) -> AccountsProtocol
    """

    SQL_FILE_PATH: str = 'apps/admin/queries/all_accounts.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> AccountsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            accounts = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return AccountsProtocol(
                accounts=[AccountModel(**account) for account in accounts]
            )

    @staticmethod
    def _prepare_sql_values() -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('aor.account_id').is_(V('null')),
            V('a.email').like('deleted%') == V('false'),
            V('a.is_deleted').is_(V('false')),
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

        account: AccountModel = self._request.get('account')
        is_admin = account.is_admin if account else False

        if not is_admin:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Only admins can get the list of customers',
                error_meta={
                    'account': account.model_dump() if account else account
                },
            )
