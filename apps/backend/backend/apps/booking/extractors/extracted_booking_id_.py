"""
backend.apps.booking.extractors.extracted_booking_id_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.reflow import Flowable


class ExtractedBookingId_(Flowable):
    """
    IntroProtocol -> ( ExtractedBookingId_ ) -> ExtractedBookingIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedBookingIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if booking_id_query_arg := self._intro.request.match_info.get(
            'booking_id'
        ):
            booking_id = booking_id_query_arg
        else:
            fields = await self._intro.request.json()
            booking_id = fields.get('booking_id')

        return ExtractedBookingIdProtocol(booking_id=booking_id)
