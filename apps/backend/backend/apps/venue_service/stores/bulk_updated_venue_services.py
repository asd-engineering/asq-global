"""
backend.apps.venue_service.stores.bulk_updated_venue_services
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import MultipleValues
from buildpg import Values
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServicesToUpdateProtocol,
)
from backend.apps.venue_service.models import VenueServiceModel
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkUpdatedVenueServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedVenueServicesToUpdateProtocol
     -> ( BulkUpdatedVenueServices ) ->
        VenueServicesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/venue_service/queries/bulk_updated_venue_services.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_venue_services: ExtractedVenueServicesToUpdateProtocol

    async def output(self) -> VenueServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_venue_services.venue_service_fields:
            return VenueServicesProtocol(venue_services=[])

        sql_values = self._prepare_sql_values()

        try:
            venue_services = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_venue_services.venue_service_fields
                },
            ) from exc
        else:
            if not venue_services or len(venue_services) != len(
                self._extracted_venue_services.venue_service_fields
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'service_ids': [
                            field.venue_service_id
                            for field in self._extracted_venue_services.venue_service_fields
                        ]
                    },
                )

            return VenueServicesProtocol(
                venue_services=[
                    VenueServiceModel(**service) for service in venue_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = [
            Values(
                venue_service_id=funcs.cast(field.venue_service_id, 'int'),
                price=funcs.cast(field.price, 'float'),
                vat_rate=funcs.cast(field.vat_rate, 'int'),
                description=funcs.cast(field.description, 'varchar'),
                is_inventory_enabled=funcs.cast(
                    field.is_inventory_enabled, 'boolean'
                ),
                is_on_demand=funcs.cast(field.is_on_demand, 'boolean'),
                is_enabled=funcs.cast(field.is_enabled, 'boolean'),
                max_inventory=funcs.cast(field.max_inventory, 'int'),
                venue_service_order_type=funcs.cast(
                    field.venue_service_order_type, 'orderitemtypes'
                ),
            )
            for field in self._extracted_venue_services.venue_service_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
        }
