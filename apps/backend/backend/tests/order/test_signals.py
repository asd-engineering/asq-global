"""
backend.tests.order.test_signals
"""

from datetime import datetime, timedelta

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order.signals.read import Read
from backend.apps.order.stores.protocols import OrderProtocol


@pytest.mark.asyncio
class TestSignals:
    _order_record = {
        'order_id': 12,
        'order_status': OrderStatusTypes.PENDING,
        'order_subtotal': 400.0,
        'service_fee': 40.0,
        'vat_total': 50.0,
        'order_total_vat_excl': 450.0,
        'order_total': 500.0,
        'order_state': OrderStateTypes.PAYMENT_PENDING,
        'ts_order_cancellation_dl': datetime.now() + timedelta(days=2),
        'payment_link': 'http://aLH8gf.ZZ',
        'order_dispute_th': 24,
    }

    def _get_specific_order_protocol(self):
        return OrderProtocol(order=OrderModel(**self._order_record))

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [(Read, '_get_specific_order_protocol', GraphOutroProtocol)],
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
