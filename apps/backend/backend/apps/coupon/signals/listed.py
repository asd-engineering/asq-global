"""
backend.apps.coupon.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.coupon.stores.protocols import CouponsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    CouponsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _coupons: CouponsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [coupon.model_dump() for coupon in self._coupons.coupons]
        return GraphOutroProtocol(response=response, is_ready=True)
