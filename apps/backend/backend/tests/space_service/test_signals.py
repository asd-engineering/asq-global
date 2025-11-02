"""
backend.tests.space_service.test_signals
"""

import pytest

from backend.apps.base.protocols import (
    GraphOutroProtocol,
    OutroProtocol,
)
from backend.apps.space_service.models import (
    AvailableSpaceServiceModel,
    SpaceServiceModel,
)
from backend.apps.space_service.signals.listed_ import (
    ListedAllSpaceServices_,
    ListedAvailableSpaceServices,
)
from backend.apps.system_service.types import (
    SystemServiceTypes,
    OrderItemTypes,
)
from backend.apps.space_service.signals.bulk_created_ import BulkCreated_
from backend.apps.space_service.signals.bulk_created import BulkCreated
from backend.apps.space_service.signals.bulk_updated import BulkUpdated
from backend.apps.space_service.signals.listed import ListedAllSpaceServices
from backend.apps.space_service.stores.protocols import (
    SpaceServicesProtocol,
    AvailableSpaceServicesProtocol,
)
from backend.apps.space_service.validators.protocols import (
    CompletedBulkUpdatedSpaceServicesProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    _space_service_record = {
        'system_service_id': 12,
        'system_service_name': 'u1gIlszpbq4BIfaYAaT0QKwAgZzQdVH1X1I4d',
        'system_service_type': SystemServiceTypes.HUMAN_RESOURCE.value,
        'order_type': OrderItemTypes.PER_ITEM_OR_PER_HOUR.value,
        'venue_service_order_type': OrderItemTypes.PER_ITEM.value,
        'expect_quantity': False,
        'allow_on_demand': True,
        'is_always_on_demand': True,
        'is_inventory_allowed': True,
        'is_vendor_manageable': False,
        'price': 14.0,
        'vat_rate': 21,
        'is_inventory_enabled': True,
        'is_enabled': False,
        'is_on_demand': False,
        'max_inventory': 1,
        'venue_service_id': 4,
        'venue_id': 1,
        'space_id': 1,
        'label_id': 1,
        'is_venue': False,
        'is_space': True,
        'is_present_in_space': True,
    }

    _available_service_record = {
        'system_service_id': 9,
        'system_service_name': 'fFV2pmYcweJTF8lN',
        'system_service_type': SystemServiceTypes.CATERING.value,
        'order_type': OrderItemTypes.STATIC.value,
        'venue_service_order_type': OrderItemTypes.STATIC.value,
        'expect_quantity': False,
        'allow_on_demand': True,
        'is_always_on_demand': True,
        'is_inventory_allowed': False,
        'is_vendor_manageable': False,
        'is_inventory_enabled': False,
        'is_enabled': True,
        'max_inventory': 0,
    }

    def _get_completed_bulk_updated_space_services_protocol(self):
        return CompletedBulkUpdatedSpaceServicesProtocol(
            space_service_records=[
                SpaceServiceModel(**self._space_service_record)
            ],
            are_updated=True,
            are_deleted=True,
        )

    @staticmethod
    def _get_completed_bulk_updated_space_services_protocol_only_delete():
        return CompletedBulkUpdatedSpaceServicesProtocol(
            space_service_records=[], are_updated=False, are_deleted=True
        )

    def _get_space_services_protocol(self):
        return SpaceServicesProtocol(
            space_services=[SpaceServiceModel(**self._space_service_record)]
        )

    def _get_available_space_services_protocol(self):
        return AvailableSpaceServicesProtocol(
            space_services=[
                AvailableSpaceServiceModel(**self._available_service_record)
            ]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                BulkCreated_,
                '_get_space_services_protocol',
                OutroProtocol,
            ),
            (
                BulkCreated,
                '_get_space_services_protocol',
                GraphOutroProtocol,
            ),
            (
                BulkUpdated,
                '_get_completed_bulk_updated_space_services_protocol',
                OutroProtocol,
            ),
            (
                BulkUpdated,
                '_get_completed_bulk_updated_space_services_protocol_only_delete',
                OutroProtocol,
            ),
            (
                ListedAllSpaceServices_,
                '_get_space_services_protocol',
                OutroProtocol,
            ),
            (
                ListedAllSpaceServices,
                '_get_space_services_protocol',
                GraphOutroProtocol,
            ),
            (
                ListedAvailableSpaceServices,
                '_get_available_space_services_protocol',
                OutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
