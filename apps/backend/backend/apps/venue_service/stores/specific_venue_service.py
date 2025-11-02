"""
backend.apps.venue_service.stores.specific_venue_service
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.venue_service.models import VenueServiceModel
from backend.reflow import Flowable
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServiceIdProtocol,
)
from backend.apps.venue_service.stores.protocols import VenueServiceProtocol
from backend.utils import exceptions


class SpecificVenueService(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueServiceIdProtocol -> (
        SpecificVenueService
    ) -> VenueServiceProtocol
    """

    SQL_FILE_PATH = 'apps/venue_service/queries/specific_venue_service.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_service_id: ExtractedVenueServiceIdProtocol

    async def output(self) -> VenueServiceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            venue_service = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if venue_service is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'venue_service_id': self._extracted_venue_service_id.venue_service_id
                    },
                )

            return VenueServiceProtocol(
                venue_service=VenueServiceModel(**venue_service)
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_service_id = funcs.cast(
            self._extracted_venue_service_id.venue_service_id, 'int'
        )

        return {
            'venue_service_id': venue_service_id,
        }
