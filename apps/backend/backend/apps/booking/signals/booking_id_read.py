"""
backend.apps.booking.signals.booking_id_read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.reflow import Flowable


class BookingIdRead(Flowable):
    """
    ExtractedBookingIdProtocol -> ( BookingIdRead ) -> GraphOutroProtocol
    """

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        booking_id = self._extracted_booking_id.booking_id
        response = {'booking_id': booking_id}

        return GraphOutroProtocol(response=response, is_ready=True)
