"""
backend.apps.booking.extractors.extracted_booking_timeslots
"""
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingTimeslotsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingTimeslots(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBookingTimeslots
    ) -> ExtractedBookingTimeslotsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingTimeslotsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        booking_start = self._graph_intro.request.get('booking_start')
        booking_end = self._graph_intro.request.get('booking_end')

        try:
            return ExtractedBookingTimeslotsProtocol(
                booking_start=booking_start, booking_end=booking_end
            )
        except ValidationError as exc:
            raise exceptions.JsonBadRequest(
                error_text=str(exc),
                entity=self.__class__.__name__,
                error_meta={
                    'booking_start': booking_start,
                    'booking_end': booking_end,
                },
                error_type=exceptions.ErrorTypes.VALIDATION,
            ) from exc
