"""
backend.apps.space.stores.space_working_time
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpaceWorkingTimeProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.venue.models import WorkingTimeModel
from backend.reflow import Flowable
from backend.utils import exceptions


class SpaceWorkingTime(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol -> ( SpaceWorkingTime ) ->
        SpaceWorkingTimeProtocol
    """

    SQL_FILE_PATH: str = 'apps/space/queries/space_working_time.sql'

    # Inputs
    _extracted_space_id: ExtractedSpaceIdProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> SpaceWorkingTimeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if records is None:
                records = []
            return SpaceWorkingTimeProtocol(
                working_time_records=[
                    WorkingTimeModel(**time) for time in records
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'space_id': space_id,
        }
