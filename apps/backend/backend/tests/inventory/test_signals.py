"""
backend.tests.inventory.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.inventory.signals.inventory_services_listed import (
    InventoryServicesListed,
)
from backend.apps.inventory.signals.space_service_balance_listed import (
    SpaceServiceBalanceListed,
)
from backend.apps.inventory.stores.protocols import (
    SpaceServiceBalanceProtocol,
    InventoryServicesProtocol,
)
from backend.apps.inventory.models import (
    SpaceServiceBalanceModel,
    InventoryServiceModel,
)
from backend.apps.system_service.types import (
    SystemServiceTypes,
    OrderItemTypes,
)


@pytest.mark.asyncio
class TestSpaceServiceBalanceListed:
    @staticmethod
    def _get_space_service_balance_protocol():
        record = SpaceServiceBalanceModel.model_validate(
            {
                'venue_service_id': 1,
                'system_service_id': 1,
                'remaining_inventory': 0,
                'max_inventory': 0,
                'is_inventory_enabled': False,
            }
        )

        return SpaceServiceBalanceProtocol(
            space_service_balance_records=[record]
        )

    async def test_space_service_balance_listed(self):
        signal = SpaceServiceBalanceListed()

        signal.input(self._get_space_service_balance_protocol())
        assert signal.is_active()
        result = await signal.output()

        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert result.is_ready


@pytest.mark.asyncio
class TestInventoryServicesListed:
    @staticmethod
    def _get_all_inventory_services_protocol():
        record = {
            'system_service_id': 1,
            'system_service_name': 'Name',
            'venue_service_id': 1,
            'price': 0.0,
            'vat_rate': 0,
            'description': 'Description',
            'max_inventory': 0,
            'system_service_type': SystemServiceTypes.FACILITY,
            'order_type': OrderItemTypes.STATIC,
            'is_enabled': False,
            'is_inventory_enabled': False,
            'is_inventory_allowed': False,
            'is_mandatory': False,
            'is_on_demand': False,
            'space_ids': [1, 2, 3],
            'is_venue': True,
            'is_space': False,
        }
        return InventoryServicesProtocol(
            inventory_service_records=[
                InventoryServiceModel.model_validate(record)
            ]
        )

    async def test_inventory_services_listed(self):
        signal = InventoryServicesListed()

        signal.input(self._get_all_inventory_services_protocol())
        assert signal.is_active()
        result = await signal.output()

        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert result.is_ready
