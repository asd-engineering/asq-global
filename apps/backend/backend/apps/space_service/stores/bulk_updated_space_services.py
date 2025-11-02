"""
backend.apps.space_service.stores.bulk_updated_space_services
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import MultipleValues, Values, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_service.extractors.protocols import (
    ExtractedSpaceServicesToUpdateProtocol,
)
from backend.apps.space_service.models import SpaceServiceModel
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkUpdatedSpaceServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedSpaceServicesToUpdateProtocol -> (
        BulkUpdatedVenueServices
    ) -> SpaceServicesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_service/queries/bulk_updated_space_services.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_space_services: ExtractedSpaceServicesToUpdateProtocol

    async def output(self) -> SpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_space_services.space_service_fields:
            return SpaceServicesProtocol(space_services=[])

        sql_values = self._prepare_sql_values()

        try:
            space_services = await self.run_query('fetch_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'space_id': self._extracted_space_id.space_id,
                },
            ) from exc
        else:
            if not space_services or len(space_services) != len(
                self._extracted_space_services.space_service_fields
            ):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'space_id': self._extracted_space_id.space_id,
                        'service_ids': [
                            field.venue_service_id
                            for field in self._extracted_space_services.space_service_fields
                        ],
                    },
                )

            return SpaceServicesProtocol(
                space_services=[
                    SpaceServiceModel(**service) for service in space_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        values = [
            Values(
                venue_service_id=funcs.cast(field.venue_service_id, 'int'),
                price=funcs.cast(field.price, 'decimal'),
                vat_rate=funcs.cast(field.vat_rate, 'int'),
                description=funcs.cast(field.description, 'varchar'),
                is_inventory_enabled=funcs.cast(
                    field.is_inventory_enabled, 'boolean'
                ),
                is_on_demand=funcs.cast(field.is_on_demand, 'boolean'),
                is_enabled=funcs.cast(field.is_enabled, 'boolean'),
                max_inventory=funcs.cast(field.max_inventory, 'int'),
                is_present_in_space=funcs.cast(
                    field.is_present_in_space, 'boolean'
                ),
                venue_service_order_type=funcs.cast(
                    field.order_type, 'orderitemtypes'
                ),
            )
            for field in self._extracted_space_services.space_service_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'space_id': space_id,
            'values': multiple_values,
        }
