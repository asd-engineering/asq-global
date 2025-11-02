"""
backend.apps.booking.extractors.extracted_booking_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.reflow import Flowable


class ExtractedBookingId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedBookingId ) -> ExtractedBookingIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        booking_id = (
            request.get('booking_id')
            or context.get('booking_id')
            or request.get('input', {}).get('booking_id')
        )

        return ExtractedBookingIdProtocol(booking_id=booking_id)
