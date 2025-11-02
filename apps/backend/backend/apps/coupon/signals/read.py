"""
backend.apps.coupon.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    CouponProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _coupon: CouponProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = (
            self._coupon.coupon.model_dump() if self._coupon.coupon else None
        )
        return GraphOutroProtocol(response=response, is_ready=True)
