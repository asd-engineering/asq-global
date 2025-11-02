"""
backend.apps.space_top.stores.edited_top_spaces
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import Values, funcs, MultipleValues

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.models import SpaceModel
from backend.apps.space.stores.protocols import (
    SpacesProtocol,
)
from backend.apps.space_top.extractors.protocols import (
    ExtractedSpaceTopUpdateFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class EditedTopSpaces(Flowable, SQLReadingMixin, CacheMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceTopUpdateFieldsProtocol -> ( EditedTopSpaces ) -> SpacesProtocol
    """

    SQL_FILE_PATH = 'apps/space_top/queries/edited_top_spaces.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_top_update_fields: ExtractedSpaceTopUpdateFieldsProtocol

    async def output(self) -> SpacesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            spaces = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            cache = self._request.app['redis']
            await self.invalidate_cache(
                cache=cache, key_pattern='get_top_spaces*'
            )

            if not self._extracted_space_top_update_fields.update_fields:
                spaces = []
            return SpacesProtocol(
                spaces=[SpaceModel(**space) for space in spaces]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = [
            Values(
                space_id=funcs.cast(field.space_id, 'int'),
                rank=funcs.cast(field.rank, 'int'),
            )
            for field in self._extracted_space_top_update_fields.update_fields
        ]

        if values:
            multiple_values = MultipleValues(*values)
        else:
            multiple_values = None

        if not multiple_values:
            self.SQL_FILE_PATH = (
                'apps/space_top/queries/deleted_top_spaces.sql'
            )

        return {
            'values': multiple_values,
        }
