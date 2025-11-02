"""
backend.apps.booking.extractors.extracted_booking_timeslots_
"""

from backend.reflow import Flowable
from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingTimeslotsProtocol,
)
from backend.utils import exceptions


class ExtractedBookingTimeslots_(Flowable):
    """
    IntroProtocol -> (
        ExtractedBookingTimeslots_
    ) -> ExtractedBookingTimeslotsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedBookingTimeslotsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()

            booking_start = fields.get('booking_start')
            booking_end = fields.get('booking_end')
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        return ExtractedBookingTimeslotsProtocol(
            booking_start=booking_start, booking_end=booking_end
        )
