"""
backend.apps.team.stores.removed_team_member
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.team.extractors.protocols import ExtractedEmailProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class RemovedTeamMember(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedEmailsProtocol -> (
        RemovedTeamMember
    ) -> AccountsProtocol
    """

    SQL_FILE_PATH: str = 'apps/team/queries/delete_team_member.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_email: ExtractedEmailProtocol

    async def output(self) -> AccountsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()

        sql_values = self._prepare_sql_values()

        try:
            accounts = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordDeletingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'email': self._extracted_email.email,
                    'organisation_id': self._request.get(
                        'account'
                    ).organisation_id,
                },
            ) from exc
        else:
            return AccountsProtocol(
                accounts=[AccountModel(**account) for account in accounts]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        email = funcs.cast(self._extracted_email.email, 'varchar')
        account: AccountModel = self._request.get('account')
        organisation_id = funcs.cast(account.organisation_id, 'int')

        return {
            'email': email,
            'organisation_id': organisation_id,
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
