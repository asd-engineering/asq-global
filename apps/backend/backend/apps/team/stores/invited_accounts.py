"""
backend.apps.team.stores.invited_accounts
"""

from typing import Any, Dict

from buildpg import V, Values

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.team.extractors.protocols import ExtractedEmailsProtocol
from backend.apps.team.stores.protocols import InvitedAccountsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class InvitedAccounts(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedEmailsProtocol -> ( InvitedAccounts ) -> InvitedAccountsProtocol
    """

    SQL_FILE_PATH: str = 'apps/admin/queries/all_accounts.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _invited_emails: ExtractedEmailsProtocol

    async def output(self) -> InvitedAccountsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            existing_accounts = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            # accounts that already exist in the system
            existing_account_emails = [
                account.get('email') for account in existing_accounts
            ]
            # accounts that are free of any team membership
            valid_existing_accounts = [
                account
                for account in existing_accounts
                if account.get('organisation_id') is None
            ]
            # new accounts to be created
            new_account_emails = list(
                set(self._invited_emails.emails) - set(existing_account_emails)
            )
            conflicting_emails = list(
                (
                    set(self._invited_emails.emails)
                    - set(new_account_emails)
                    - {
                        account.get('email')
                        for account in valid_existing_accounts
                    }
                )
            )

            if not any([new_account_emails, valid_existing_accounts]):
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity='email',
                    error_key='team_members.already_members',
                    error_text=(
                        "Some users can't be invited as a team members probably because they are vendors"
                        "of the other organisations."
                    ),
                    error_meta={'conflicting_emails': conflicting_emails},
                )

            return InvitedAccountsProtocol(
                existing_accounts=[
                    AccountModel(**account)
                    for account in valid_existing_accounts
                ],
                new_accounts=new_account_emails,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        invited_emails = self._invited_emails.emails
        where_clause = V('a.email').in_(Values(*invited_emails))

        return {
            'where': where_clause,
        }
