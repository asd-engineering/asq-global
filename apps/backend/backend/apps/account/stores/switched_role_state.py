"""
backend.apps.account.stores.switched_role_state
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
    ExtractedUserRoleStateProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SwitchedRoleState(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol |
    ExtractedUserRoleStateProtocol -> (
        SwitchedRoleState
    ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/account/queries/switch_role_state.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_role_state: ExtractedUserRoleStateProtocol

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
                error_meta={
                    'account_id': self._extracted_account_id.account_id
                },
            ) from exc
        else:
            if account is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'account_id': self._extracted_account_id.account_id
                    },
                )
            return AccountProtocol(account=AccountModel(**account))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        role_state = funcs.cast(
            self._extracted_role_state.role_state.value, 'accountstates'
        )

        return {
            'account_id': account_id,
            'role_state': role_state,
        }
