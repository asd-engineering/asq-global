"""
backend.tests.coupon.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.coupon.models import CouponModel
from backend.apps.coupon.signals.listed import Listed
from backend.apps.coupon.signals.read import Read
from backend.apps.coupon.stores.protocols import (
    CouponProtocol,
    CouponsProtocol,
)
from backend.tests.coupon import COUPON_MOCK


@pytest.mark.asyncio
class TestSignals:
    _coupon = COUPON_MOCK

    def _get_coupon_protocol(self):
        return CouponProtocol(coupon=CouponModel(**self._coupon.copy()))

    def _get_coupons_protocol(self):
        return CouponsProtocol(coupons=[CouponModel(**self._coupon.copy())])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Read, '_get_coupon_protocol', GraphOutroProtocol),
            (Listed, '_get_coupons_protocol', GraphOutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal = signal_class()

        signal.input(getattr(self, protocol_func)())
        assert signal.is_active()

        result = await signal.output()
        assert isinstance(result, expected_output_protocol)
        assert result.is_ready
