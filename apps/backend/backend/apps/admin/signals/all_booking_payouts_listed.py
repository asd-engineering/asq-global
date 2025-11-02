"""
backend.apps.admin.signals.all_booking_payouts_listed
"""

from backend.apps.admin.stores.protocols import BookingPayoutsProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.reflow import Flowable


class AllBookingPayoutsListed(Flowable):
    """
    BookingPayoutsProtocol -> ( AllBookingPayoutsListed ) -> GraphOutroProtocol
    """

    # Inputs
    _bookings: BookingPayoutsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [record.model_dump() for record in self._bookings.bookings]
        return GraphOutroProtocol(response=response, is_ready=True)
