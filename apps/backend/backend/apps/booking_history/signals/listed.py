"""
backend.apps.booking_history.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking_history.stores.protocols import (
    BookingHistoryProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    BookingHistoryProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _booking_history: BookingHistoryProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            history.model_dump()
            for history in self._booking_history.booking_history
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
