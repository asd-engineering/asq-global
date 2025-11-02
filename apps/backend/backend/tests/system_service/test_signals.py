"""
backend.tests.system_service.test_signals
"""

import pytest

from backend.apps.base.protocols import OutroProtocol
from backend.apps.system_service.models import BaseSystemServiceModel
from backend.apps.system_service.signals.listed import Listed
from backend.apps.system_service.stores.protocols import SystemServicesProtocol


SYSTEM_SERVICES = [
    {
        'system_service_id': 1,
        'system_service_name': 'A6Zln5KOmZ4EqSHC6LZarvsNCnjOspD',
        'system_service_type': 'FACILITY',
        'description': 'HOMgQc8q9CB4mKrD',
        'order_type': 'PER_ITEM_OR_PER_HOUR',
        'venue_service_order_type': 'PER_ITEM',
        'expect_quantity': True,
        'allow_on_demand': False,
        'is_always_on_demand': False,
        'is_inventory_allowed': True,
        'is_vendor_manageable': False,
        'is_space': True,
        'is_venue': False,
    },
    {
        'system_service_id': 2,
        'system_service_name': 'A6Zln5KOmZ4EqSHC6LZarvsNCnjOspD',
        'system_service_type': 'CATERING',
        'description': 'HOMgQc8q9CB4mKrD',
        'order_type': 'STATIC',
        'venue_service_order_type': 'STATIC',
        'expect_quantity': True,
        'allow_on_demand': False,
        'is_always_on_demand': False,
        'is_inventory_allowed': True,
        'is_vendor_manageable': False,
        'is_space': False,
        'is_venue': True,
    },
]


@pytest.mark.asyncio
class TestListed:
    @staticmethod
    def _get_all_services_protocol():
        return SystemServicesProtocol(
            system_services=[
                BaseSystemServiceModel(**service)
                for service in SYSTEM_SERVICES
            ]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [(Listed, '_get_all_services_protocol', OutroProtocol)],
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
