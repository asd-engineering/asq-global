"""
backend.tests.space_service.test_validators
"""

import pytest

from backend.apps.space_service.models import SpaceServiceModel
from backend.apps.system_service.types import (
    SystemServiceTypes,
    OrderItemTypes,
)
from backend.apps.space_service.stores.protocols import (
    SpaceServicesProtocol,
    BulkDeletedSpaceServicesProtocol,
)
from backend.apps.space_service.validators.completed_bulk_updated_space_services import (
    CompletedBulkUpdatedSpaceServices,
)
from backend.apps.space_service.validators.protocols import (
    CompletedBulkUpdatedSpaceServicesProtocol,
)


@pytest.mark.asyncio
class TestCompletedBulkUpdatedSpaceServices:
    _service = {
        'system_service_id': 5,
        'system_service_name': 'CPF2q34VVlVAC0iXDa',
        'system_service_type': SystemServiceTypes.FACILITY.value,
        'order_type': OrderItemTypes.PER_ITEM.value,
        'venue_service_order_type': OrderItemTypes.PER_ITEM.value,
        'expect_quantity': False,
        'allow_on_demand': False,
        'is_always_on_demand': True,
        'is_inventory_allowed': False,
        'is_vendor_manageable': False,
        'price': 4.0,
        'vat_rate': 9,
        'is_inventory_enabled': True,
        'is_enabled': True,
        'venue_service_id': 7,
        'venue_id': 2,
        'space_id': 8,
        'label_id': 4,
        'is_venue': False,
        'is_space': True,
        'is_present_in_space': True,
    }

    def _get_space_services_protocol(self):
        return SpaceServicesProtocol(
            space_services=[SpaceServiceModel(**self._service)]
        )

    @staticmethod
    def _get_bulk_deleted_space_services_protocol():
        return BulkDeletedSpaceServicesProtocol(
            are_deleted=True, deleted_ids=[]
        )

    async def test_completed_bulk_updated_space_services(self):
        validator = CompletedBulkUpdatedSpaceServices()

        bulk_updated_space_services_protocol = (
            self._get_space_services_protocol()
        )
        validator.input(bulk_updated_space_services_protocol)
        assert not validator.is_active()

        bulk_deleted_space_services_protocol = (
            self._get_bulk_deleted_space_services_protocol()
        )
        validator.input(bulk_deleted_space_services_protocol)
        assert validator.is_active()

        result = await validator.output()
        assert isinstance(result, CompletedBulkUpdatedSpaceServicesProtocol)
        assert result.space_service_records
        assert result.are_updated
        assert result.are_deleted
