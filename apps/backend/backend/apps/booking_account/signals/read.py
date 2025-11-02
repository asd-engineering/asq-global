"""
backend.apps.booking_account.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.reflow import Flowable


class Read(Flowable):
    """
    BookingAccountProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _booking_account: BookingAccountProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        payer = self._booking_account.payer
        response = self._booking_account.payer.model_dump() if payer else {}
        return GraphOutroProtocol(response=response, is_ready=True)
