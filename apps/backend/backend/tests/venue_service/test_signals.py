"""
backend.tests.venue_service.test_signals
"""

import random
import string
from typing import List

import pytest

from backend.apps.base.protocols import (
    GraphOutroProtocol,
)
from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.apps.system_service.types import (
    OrderItemTypes,
)
from backend.apps.venue_service.models import VenueServiceModel
from backend.apps.venue_service.signals.bulk_created import BulkCreated
from backend.apps.venue_service.signals.bulk_updated import BulkUpdated
from backend.apps.venue_service.signals.listed import Listed
from backend.apps.venue_service.signals.listed_ import Listed_
from backend.apps.venue_service.signals.read import Read
from backend.apps.venue_service.stores.protocols import VenueServiceProtocol
from backend.apps.venue_service.stores.protocols import (
    VenueServicesProtocol,
)
from backend.apps.venue_service.validators.protocols import (
    CompletedBulkUpdatedVenueServicesProtocol,
)
from backend.apps.system_service.types import SERVICE_TYPES


# Functions for randomizing the venue service fields
def _random_int(max_value: int) -> int:
    return random.randint(0, max_value)


def _random_positive_int(max_value: int) -> int:
    return random.randint(1, max_value)


def _random_float(max_value: float) -> float:
    return random.uniform(0.0, max_value)


def _random_str(max_length: int) -> str:
    chars = f'{string.ascii_letters} {string.digits}'
    length = random.randint(1, max_length)
    return ''.join(random.choice(chars) for _ in range(length))


def _random_bool() -> bool:
    return random.choice([True, False])


def _random_type(types: List[str]) -> str:
    return random.choice(types)


@pytest.mark.asyncio
class TestSignals:
    _venue_service = {
        'system_service_id': _random_positive_int(max_value=100),
        'system_service_name': _random_str(max_length=40),
        'system_service_type': _random_type(SERVICE_TYPES),
        'order_type': OrderItemTypes.PER_ITEM,
        'venue_service_order_type': OrderItemTypes.PER_ITEM,
        'expect_quantity': _random_bool(),
        'allow_on_demand': _random_bool(),
        'is_always_on_demand': _random_bool(),
        'is_inventory_allowed': _random_bool(),
        'is_mandatory': _random_bool(),
        'is_vendor_manageable': _random_bool(),
        'venue_service_id': _random_positive_int(max_value=100),
        'venue_id': _random_positive_int(max_value=100),
        'price': _random_float(max_value=100.0),
        'vat_rate': _random_int(max_value=100),
        'description': _random_str(max_length=100),
        'is_inventory_enabled': _random_bool(),
        'is_enabled': _random_bool(),
        'is_on_demand': _random_bool(),
        'max_inventory': _random_int(max_value=100),
        'is_venue': _random_bool(),
        'is_space': _random_bool(),
        'system_service_order_type': OrderItemTypes.PER_HOUR.value,
    }

    def _get_venue_service_protocol(self):
        return VenueServiceProtocol(
            venue_service=VenueServiceModel(**self._venue_service)
        )

    def _get_venue_services_protocol(self):
        return VenueServicesProtocol(
            venue_services=[VenueServiceModel(**self._venue_service)]
        )

    def _get_completed_bulk_updated_venue_services_protocols_only_update(self):
        return CompletedBulkUpdatedVenueServicesProtocol(
            venue_service_records=[VenueServiceModel(**self._venue_service)],
            are_updated=True,
            are_deleted=False,
        )

    @staticmethod
    def _get_completed_bulk_updated_venue_services_protocols_only_delete():
        return CompletedBulkUpdatedVenueServicesProtocol(
            venue_service_records=[], are_updated=False, are_deleted=True
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                Read,
                '_get_venue_service_protocol',
                GraphOutroProtocol,
            ),
            (
                Listed,
                '_get_venue_services_protocol',
                GraphOutroProtocol,
            ),
            (
                Listed_,
                '_get_venue_services_protocol',
                OutroProtocol,
            ),
            (
                BulkCreated,
                '_get_venue_services_protocol',
                OutroProtocol,
            ),
            # Case when services are only updated
            (
                BulkUpdated,
                '_get_completed_bulk_updated_venue_services_protocols_only_update',
                OutroProtocol,
            ),
            # Case when services are not updated but deleted
            (
                BulkUpdated,
                '_get_completed_bulk_updated_venue_services_protocols_only_delete',
                OutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == BulkCreated:
            signal_.input(SpaceServicesProtocol(space_services=[]))

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
