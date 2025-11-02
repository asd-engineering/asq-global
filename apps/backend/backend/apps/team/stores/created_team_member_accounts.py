"""
backend.apps.team.stores.created_team_member_accounts
"""

import re
from typing import Any, Dict

from asyncpg import UniqueViolationError
from buildpg import funcs, MultipleValues, Values

from backend.apps.account.models import LocaleType, AccountModel
from backend.apps.account.types import UserRoleStates, UserEventPermissionType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.team.stores.protocols import (
    InvitedAccountsProtocol,
    CreatedTeamMemberAccountsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedTeamMemberAccounts(SQLReadingMixin, Flowable):
    """
    DBConnectedProtocol |
    InvitedAccountsProtocol -> (
        CreatedTeamMemberAccounts
    ) -> CreatedTeamMemberAccountsProtocol
    """

    SQL_FILE_PATH: str = 'apps/team/queries/insert_team_member_accounts.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _invited_users: InvitedAccountsProtocol

    async def output(self) -> CreatedTeamMemberAccountsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        existing_accounts = self._invited_users.existing_accounts

        if not self._invited_users.new_accounts:
            # no need to create team member accounts as there are no new emails received
            return CreatedTeamMemberAccountsProtocol(
                existing_accounts=existing_accounts, new_accounts=[]
            )

        sql_values = self._prepare_sql_values()

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except UniqueViolationError as exc:
            exc_dict = exc.as_dict()
            if exc_dict.get('constraint_name') == 'ix_account_email':
                email_match = re.findall(
                    r'[\w\.+-]+@[\w\.-]+', exc_dict.get('detail')
                )
                message = (
                    email_match[0] if email_match else 'Email already exists'
                )
                raise exceptions.RecordCreatingError(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity='email',
                    error_key='email.exists',
                    error_text=message,
                    error_meta={'email': message},
                ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'fields': self._invited_users.new_accounts},
            ) from exc
        else:
            return CreatedTeamMemberAccountsProtocol(
                existing_accounts=existing_accounts,
                new_accounts=[AccountModel(**account) for account in records],
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = [
            Values(
                email=funcs.cast(email, 'varchar'),
                first_name=funcs.cast(self._get_name(email, 0), 'varchar'),
                last_name=funcs.cast(self._get_name(email, 1), 'varchar'),
                phone=funcs.cast(None, 'varchar'),
                is_subscribed=funcs.cast(False, 'boolean'),
                locale=funcs.cast(LocaleType.NL.value, 'varchar'),
                account_state=funcs.cast(
                    UserRoleStates.VENDOR.value, 'accountstates'
                ),
                email_verified=funcs.cast(False, 'boolean'),
                phone_verified=funcs.cast(False, 'boolean'),
                is_pending_update=funcs.cast(False, 'boolean'),
                event_permissions=funcs.cast(
                    {
                        UserEventPermissionType.ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC: True,
                        UserEventPermissionType.ALLOWED_TO_SET_SPACE_BOOKING_TYPES: True,
                        UserEventPermissionType.ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR: False,
                    },
                    'jsonb',
                ),
            )
            for email in self._invited_users.new_accounts
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }

    @staticmethod
    def _get_name(email: str, index: int) -> str:
        domain = email.split('@')[0]
        first_name = domain.split('.')
        if len(first_name) > 1:
            return first_name[index].title()
        first_name = domain.split('-')
        if len(first_name) > 1:
            return first_name[index].title()
        first_name = domain.split('_')
        if len(first_name) > 1:
            return first_name[index].title()

        return domain.title() if index == 0 else 'User'
