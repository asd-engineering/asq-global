"""
backend.apps.account_organisation.validators.unique_ownership
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account_organisation.validators.protocols import (
    UniqueOwnershipProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.role.stores.protocols import RoleProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UniqueOwnership(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol |
    RoleProtocol -> (
        UniqueOwnership
    ) -> UniqueOwnershipProtocol
    """

    SQL_FILE_PATH: str = 'apps/account_organisation/queries/specific_account_organisation_role.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _owner_role: RoleProtocol

    async def output(self) -> UniqueOwnershipProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            account_organisation_role = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'account_id': self._extracted_account_id.account_id,
                    'role_id': self._owner_role.role.role_id,
                },
            ) from exc
        else:
            if account_organisation_role is not None:
                raise exceptions.ConflictStateError(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_text='Only one organization can be owned by the vendor',
                    error_key='account_organisation_role.already_has_organisation',
                    error_meta={
                        'account_id': self._extracted_account_id.account_id,
                        'role_id': self._owner_role.role.role_id,
                    },
                )

        return UniqueOwnershipProtocol(is_allowed=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        role_id = funcs.cast(self._owner_role.role.role_id, 'int')
        organisation_id = funcs.cast(None, 'int')

        return {
            'account_id': account_id,
            'organisation_id': organisation_id,
            'role_id': role_id,
        }
