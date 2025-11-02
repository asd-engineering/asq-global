"""
backend.apps.inventory.stores.bulk_linked_space_services
"""

from typing import Any, Dict

from asyncpg import NotNullViolationError, ForeignKeyViolationError
from buildpg import funcs, Values

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.inventory.models import InventoryServiceModel
from backend.apps.inventory.stores.protocols import InventoryServicesProtocol
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdsProtocol
from backend.apps.venue_service.stores.protocols import (
    EnsuredVenueServiceIdProtocol,
)
from backend.apps.inventory.extractors.protocols import (
    ExtractedInventoryServiceProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkLinkedSpaceServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    EnsuredVenueServiceIdProtocol |
    ExtractedLabelIdProtocol |
    ExtractedInventoryServiceProtocol |
    ExtractedSpaceIdsProtocol -> (
        BulkLinkedSpaceServices
    ) -> InventoryServicesProtocol
    """

    SQL_FILE_PATH = 'apps/inventory/queries/bulk_linked_space_services.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _ensured_venue_service_id: EnsuredVenueServiceIdProtocol
    _extracted_label_id: ExtractedLabelIdProtocol
    _extracted_inventory_service: ExtractedInventoryServiceProtocol
    _extracted_space_ids: ExtractedSpaceIdsProtocol

    async def output(self) -> InventoryServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            service = await self.run_query('fetchrow_b', **sql_values)
        except NotNullViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'venue_service_id': self._ensured_venue_service_id.venue_service_id
                },
            ) from exc
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'venue_service_id': self._ensured_venue_service_id.venue_service_id
                },
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if self._extracted_space_ids.space_ids and len(
                self._extracted_space_ids.space_ids
            ) != len(service.get('space_ids')):
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'space_ids': self._extracted_space_ids.space_ids
                    },
                )
            if not service:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'venue_service_id': self._ensured_venue_service_id.venue_service_id
                    },
                )

        return InventoryServicesProtocol(
            inventory_service_records=[InventoryServiceModel(**service)]
        )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = Values(
            venue_service_id=funcs.cast(
                self._ensured_venue_service_id.venue_service_id, 'int'
            ),
            price=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.price,
                'decimal',
            ),
            vat_rate=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.vat_rate,
                'int',
            ),
            description=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.description,
                'varchar',
            ),
            is_enabled=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.is_enabled,
                'boolean',
            ),
            is_mandatory=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.is_mandatory,
                'boolean',
            ),
            max_inventory=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.max_inventory,
                'int',
            ),
            order_type=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.order_type,
                'orderitemtypes',
            ),
            is_inventory_enabled=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.is_inventory_enabled,
                'boolean',
            ),
            is_on_demand=funcs.cast(
                self._extracted_inventory_service.inventory_service_fields.is_on_demand,
                'boolean',
            ),
            label_id=funcs.cast(self._extracted_label_id.label_id, 'int'),
        )
        space_ids_values = (
            Values(*self._extracted_space_ids.space_ids)
            if self._extracted_space_ids.space_ids
            else Values(0)
        )

        return {
            'values': values,
            'space_ids_values': space_ids_values,
        }
