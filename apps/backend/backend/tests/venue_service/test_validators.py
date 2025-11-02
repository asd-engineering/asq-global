"""
backend.tests.venue_service.test_validators
"""

import pytest

from backend.apps.system_service.types import (
    OrderItemTypes,
    SystemServiceTypes,
)
from backend.apps.venue_service.models import VenueServiceModel
from backend.apps.venue_service.stores.protocols import (
    VenueServicesProtocol,
    BulkDeletedVenueServicesProtocol,
)
from backend.apps.venue_service.validators.completed_bulk_updated_venue_services import (
    CompletedBulkUpdatedVenueServices,
)
from backend.apps.venue_service.validators.protocols import (
    CompletedBulkUpdatedVenueServicesProtocol,
)


@pytest.mark.asyncio
class TestCompletedBulkUpdatedVenueServices:
    @staticmethod
    def _get_venue_services_protocol():
        record = {
            'system_service_id': 1,
            'system_service_name': 'gZ',
            'system_service_type': SystemServiceTypes.FACILITY,
            'order_type': OrderItemTypes.PER_HOUR,
            'venue_service_order_type': OrderItemTypes.PER_HOUR,
            'expect_quantity': True,
            'allow_on_demand': True,
            'is_always_on_demand': True,
            'is_inventory_allowed': True,
            'is_mandatory': False,
            'is_vendor_manageable': False,
            'venue_service_id': 5,
            'venue_id': 3,
            'price': 0.0,
            'vat_rate': 0,
            'description': 'UpJZruqlRzQ',
            'is_inventory_enabled': False,
            'is_enabled': True,
            'is_on_demand': True,
            'max_inventory': 11,
            'is_venue': True,
            'is_space': False,
        }
        return VenueServicesProtocol(
            venue_services=[VenueServiceModel(**record)]
        )

    @staticmethod
    def _get_bulk_deleted_venue_services_protocol():
        return BulkDeletedVenueServicesProtocol(
            are_deleted=True, deleted_ids=[]
        )

    async def test_completed_bulk_updated_venue_services(self):
        completed_bulk_updated_venue_services = (
            CompletedBulkUpdatedVenueServices()
        )

        bulk_updated_venue_services_protocol = (
            self._get_venue_services_protocol()
        )
        completed_bulk_updated_venue_services.input(
            bulk_updated_venue_services_protocol
        )
        assert not completed_bulk_updated_venue_services.is_active()

        bulk_deleted_venue_services_protocol = (
            self._get_bulk_deleted_venue_services_protocol()
        )
        completed_bulk_updated_venue_services.input(
            bulk_deleted_venue_services_protocol
        )
        assert completed_bulk_updated_venue_services.is_active()

        result = await completed_bulk_updated_venue_services.output()

        assert isinstance(result, CompletedBulkUpdatedVenueServicesProtocol)
        assert result.venue_service_records
        assert result.are_updated
        assert result.are_deleted
