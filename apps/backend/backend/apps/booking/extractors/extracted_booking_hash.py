"""
backend.apps.booking.extractors.extracted_booking_hash
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingHashProtocol,
)
from backend.reflow import Flowable


class ExtractedBookingHash(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedBookingHash ) -> ExtractedBookingHashProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingHashProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        booking_hash = (
            request.get('booking_hash')
            or context.get('booking_hash')
            or request.get('input', {}).get('booking_hash')
        )

        return ExtractedBookingHashProtocol(booking_hash=booking_hash)
