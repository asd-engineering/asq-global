"""
backend.tests.order_item.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.signals.listed import Listed
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.order_item.types import OrderItemStatuses, OrderItemTypes


@pytest.mark.asyncio
class TestSignals:
    _order_item_record = {
        'order_item_id': 1,
        'order_id': 1,
        'booking_id': 1,
        'order_item_status': OrderItemStatuses.PENDING,
        'reference_id': 2,
        'order_item_price': 10.0,
        'service_fee_rate': 15,
        'service_fee': 1.5,
        'vat_rate': 21,
        'vat': 2.415,
        'order_item_total': 13.915,
        'quantity': 1,
        'discount': 0,
        'order_item_type': OrderItemTypes.CONFIGURATION,
    }

    def _get_all_order_items_protocol(self):
        return OrderItemsProtocol(
            order_items=[
                OrderItemModel.model_validate(self._order_item_record)
            ]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [(Listed, '_get_all_order_items_protocol', GraphOutroProtocol)],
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
        assert hasattr(result, 'is_ready')
        assert result.is_ready
