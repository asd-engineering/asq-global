"""
backend.apps.space.stores.customer_favorite_spaces
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import SpacesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CustomerFavoriteSpaces(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedAccountIdProtocol |
    ExtractedPaginationProtocol -> (
        CustomerFavoriteSpaces
    ) -> SpacesProtocol
    """

    SQL_FILE_PATH = 'apps/space/queries/customer_favorite_spaces.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_account_id: ExtractedAccountIdProtocol
    _extracted_pagination: ExtractedPaginationProtocol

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

        account_id = funcs.cast(self._extracted_account_id.account_id, 'int')
        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')

        return {
            'account_id': account_id,
            'page': page,
            'size': size,
        }
