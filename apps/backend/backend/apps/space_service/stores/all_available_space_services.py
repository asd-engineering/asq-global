"""
backend.apps.space_service.stores.all_available_space_services
"""

from typing import Any, Dict

from asyncpg import NoDataFoundError
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space_service.models import AvailableSpaceServiceModel
from backend.apps.space_service.stores.protocols import (
    AvailableSpaceServicesProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllAvailableSpaceServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol -> (
        AllAvailableSpaceServices
    ) -> AvailableSpaceServicesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_service/queries/all_available_space_services.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> AvailableSpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            space_services = await self.run_query('fetch_b', **sql_values)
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
            return AvailableSpaceServicesProtocol(
                space_services=[
                    AvailableSpaceServiceModel(**service)
                    for service in space_services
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
