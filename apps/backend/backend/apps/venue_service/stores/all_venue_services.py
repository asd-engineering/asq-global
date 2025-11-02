"""
backend.apps.venue_service.stores.all_venue_services
"""

from typing import Any, Dict

from asyncpg.exceptions import NoDataFoundError
from buildpg import funcs

from backend.apps.venue_service.models import VenueServiceModel
from backend.reflow import Flowable
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.utils import exceptions


class AllVenueServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol -> (
        AllVenueServices
    ) -> VenueServicesProtocol
    """

    SQL_FILE_PATH = 'apps/venue_service/queries/all_venue_services.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> VenueServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            venue_services = await self.run_query('fetch_b', **sql_values)
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return VenueServicesProtocol(
                venue_services=[
                    VenueServiceModel(**service) for service in venue_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'venue_id': venue_id,
        }
