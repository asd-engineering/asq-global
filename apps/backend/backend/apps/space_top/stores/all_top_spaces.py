"""
backend.apps.space_top.stores.all_top_spaces
"""
from typing import Optional, Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import (
    SpacesProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class AllTopSpaces(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllTopSpaces ) -> SpacesProtocol
    """

    SQL_FILE_PATH = 'apps/space_top/queries/all_top_spaces.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> SpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            spaces = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesProtocol(
                spaces=[SpaceModel(**space) for space in spaces]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        account: Optional[AccountModel] = self._request.get('account')
        account_id = account.account_id if account else None

        return {
            'account_id': funcs.cast(account_id, 'int'),
        }
