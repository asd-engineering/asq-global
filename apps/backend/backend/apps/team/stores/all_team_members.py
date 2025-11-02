"""
backend.apps.team.stores.all_team_members
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.role_type import RoleType
from backend.reflow import Flowable
from backend.utils import exceptions


class AllTeamMembers(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        AllTeamMembers
    ) -> AccountsProtocol
    """

    SQL_FILE_PATH: str = 'apps/team/queries/all_team_members.sql'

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
                entity=self.__class__.__name__, error_text=str(exc)
            ) from exc
        else:
            return AccountsProtocol(
                accounts=[AccountModel(**account) for account in accounts]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(account.organisation_id, 'int')
        where_clause = V('true')

        return {
            'organisation_id': organisation_id,
            'where': where_clause,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        organisation_id = account.organisation_id
        if not organisation_id:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='The vendor has no organisation created',
                error_meta={'account': account.model_dump()},
            )

        if account.role_type != RoleType.OWNER.value:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Current user is not a vendor',
                error_meta={'account': account.model_dump()},
            )
