"""
backend.apps.admin.stores.specific_account
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificAccount(SQLReadingMixin, Flowable):
    """
    ExtractedAccountIdProtocol |
    DBConnectedProtocol -> ( SpecificAccount ) -> AccountProtocol
    """

    SQL_FILE_PATH: str = 'apps/admin/queries/specific_account.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol

    async def output(self) -> AccountProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            account = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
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

        return {
            'account_id': account_id,
        }
