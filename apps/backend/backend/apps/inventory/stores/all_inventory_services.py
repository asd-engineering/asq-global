"""
backend.apps.inventory.stores.all_inventory_services
"""

from typing import Any, Dict

from asyncpg.exceptions import NoDataFoundError
from buildpg import funcs

from backend.apps.inventory.models import InventoryServiceModel
from backend.reflow import Flowable
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.base.extractors.protocols import ExtractedPaginationProtocol
from backend.apps.inventory.stores.protocols import InventoryServicesProtocol
from backend.utils import exceptions


class AllInventoryServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueIdProtocol |
    ExtractedPaginationProtocol -> (
        AllInventoryServices
    ) -> InventoryServicesProtocol
    """

    SQL_FILE_PATH = 'apps/inventory/queries/all_inventory_services.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_pagination: ExtractedPaginationProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> InventoryServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            services = await self.run_query('fetch_b', **sql_values)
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
            return InventoryServicesProtocol(
                inventory_service_records=[
                    InventoryServiceModel(**service) for service in services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        page = funcs.cast(self._extracted_pagination.pagination.page, 'int')
        size = funcs.cast(self._extracted_pagination.pagination.size, 'int')
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'page': page,
            'size': size,
            'venue_id': venue_id,
        }
