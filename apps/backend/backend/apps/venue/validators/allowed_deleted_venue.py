"""
backend.apps.venue.validators.allowed_deleted_venue
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue.validators.protocols import AllowedDeletedVenueProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllowedDeletedVenue(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol -> (
        AllowedDeletedVenue
    ) -> AllowedDeletedVenueProtocol
    """

    SQL_FILE_PATH = 'apps/venue/queries/allowed_deleted_venue.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> AllowedDeletedVenueProtocol:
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
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            ) from exc
        else:
            return AllowedDeletedVenueProtocol(
                is_allowed=not is_deletion_allowed
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'venue_id': venue_id,
        }
