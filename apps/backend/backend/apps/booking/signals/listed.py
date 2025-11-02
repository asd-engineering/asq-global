"""
backend.apps.booking.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.stores.protocols import BookingsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    BookingsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _bookings: BookingsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [record.model_dump() for record in self._bookings.bookings]
        return GraphOutroProtocol(response=response, is_ready=True)
