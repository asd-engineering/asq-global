"""
backend.tests.booking_history.test_signals
"""

from datetime import datetime

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.booking_history.models import BookingHistoryModel
from backend.apps.booking_history.signals.listed import Listed
from backend.apps.booking_history.stores.protocols import (
    BookingHistoryProtocol,
)
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes


@pytest.mark.asyncio
class TestSignals:
    _booking_history = {
        'booking_status': BookingStatusTypes.PENDING,
        'order_status': OrderStatusTypes.PENDING,
        'order_state': OrderStateTypes.PAYMENT_PENDING,
        'ts_created': datetime.now(),
    }

    def _get_booking_history_protocol(self):
        return BookingHistoryProtocol(
            booking_history=[BookingHistoryModel(**self._booking_history)]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func',
        [
            (Listed, '_get_booking_history_protocol'),
        ],
    )
    async def test_signals(self, signal_class, protocol_func):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert result.is_ready
