"""
backend.apps.account_organisation.stores.created_account_organisation_role
"""

from typing import Any, Dict

from asyncpg.exceptions import UniqueViolationError
from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account_organisation.models import (
    AccountOrganisationRoleModel,
)
from backend.apps.account_organisation.stores.protocols import (
    AccountOrganisationRoleProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.organisation.stores.protocols import OrganisationProtocol
from backend.apps.role.stores.protocols import RoleProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedAccountOrganisationRole(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol |
    RoleProtocol |
    OrganisationProtocol -> (
        CreatedAccountOrganisationRole
    ) -> AccountOrganisationRoleProtocol
    """

    SQL_FILE_PATH: str = 'apps/account_organisation/queries/created_account_organisation_role.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _organisation: OrganisationProtocol
    _owner_role: RoleProtocol

    async def output(self) -> AccountOrganisationRoleProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            account_organisation_role = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except UniqueViolationError as exc:
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                error_text='This account is already an owner of another organization',
                entity=self.__class__.__name__,
                error_key='account_organisation_role.already_exists',
                error_meta={
                    'account_id': self._extracted_account_id.account_id,
                    'role_id': self._owner_role.role.role_id,
                    'organisation_id': self._organisation.organisation.organisation_id,
                },
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': self._extracted_account_id.account_id,
                    'role_id': self._owner_role.role.role_id,
                    'organisation_id': self._organisation.organisation.organisation_id,
                },
            ) from exc
        else:
            return AccountOrganisationRoleProtocol(
                account_organisation_role=AccountOrganisationRoleModel(
                    **account_organisation_role
                )
                if account_organisation_role
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        role_id = funcs.cast(self._owner_role.role.role_id, 'int')
        organisation_id = funcs.cast(
            self._organisation.organisation.organisation_id, 'int'
        )

        return {
            'account_id': account_id,
            'organisation_id': organisation_id,
            'role_id': role_id,
        }
