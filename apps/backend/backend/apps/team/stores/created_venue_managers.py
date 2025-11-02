"""
backend.apps.team.stores.created_venue_managers
"""

from typing import Any, Dict

from asyncpg import UniqueViolationError
from buildpg import MultipleValues, Values, V, funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.chat.stores.protocols import CreatedChatTokensProtocol

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.role_type import RoleType
from backend.apps.role.stores.protocols import RoleProtocol
from backend.apps.team.stores.protocols import (
    CreatedTeamMemberAccountsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedVenueManagers(SQLReadingMixin, Flowable):
    """
    DBConnectedProtocol |
    CreatedTeamMemberAccountsProtocol |
    CreatedChatTokensProtocol |
    RoleProtocol -> (
        CreatedVenueManagers
    ) -> AccountsProtocol
    """

    SQL_FILE_PATH: str = 'apps/team/queries/create_venue_managers.sql'

    # Inputs
    _created_chat_tokens: CreatedChatTokensProtocol
    _created_team_members: CreatedTeamMemberAccountsProtocol
    _db_connected: DBConnectedProtocol
    _role: RoleProtocol

    async def output(self) -> AccountsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        sql_values = self._prepare_sql_values()

        try:
            accounts = await self.run_query('fetch_b', **sql_values)
        except UniqueViolationError as exc:
            exc_dict = exc.as_dict()
            raise exceptions.RecordCreatingError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='team_member.already_invited',
                error_text='Team member already invited',
                error_meta={'message': exc_dict.get('detail')},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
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
        role_id = self._role.role.role_id
        existing_accounts = self._created_team_members.existing_accounts
        new_accounts = self._created_team_members.new_accounts
        all_accounts = existing_accounts + new_accounts
        where_clause = V('r.role_type') == RoleType.VENUE_MANAGER.value
        values = [
            Values(
                account_id=account.account_id,
                organisation_id=organisation_id,
                role_id=role_id,
            )
            for account in all_accounts
        ]
        multiple_values = MultipleValues(*values)

        return {
            'organisation_id': organisation_id,
            'values': multiple_values,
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
                error_key='organisation.not_created',
                error_text='The vendor has no organisation created',
                error_meta={'account': account.model_dump()},
            )
