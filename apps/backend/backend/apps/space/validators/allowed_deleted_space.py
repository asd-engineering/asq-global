"""
backend.apps.space.validators.allowed_deleted_space
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceIdProtocol,
)
from backend.apps.space.validators.protocols import AllowedDeletedSpaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllowedDeletedSpace(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol -> (
        AllowedDeletedSpace
    ) -> AllowedDeletedSpaceProtocol
    """

    SQL_FILE_PATH = 'apps/space/queries/allowed_deleted_space.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> AllowedDeletedSpaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            is_deletion_allowed = await self.run_query(
                'fetchval_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        else:
            return AllowedDeletedSpaceProtocol(
                is_allowed=not is_deletion_allowed
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'space_id': space_id,
        }
