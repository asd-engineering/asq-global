"""
backend.apps.booking.extractors.extracted_booking_fields
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingFields_(Flowable):
    """
    IntroProtocol -> (
        ExtractedBookingFields_
    ) -> ExtractedBookingFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedBookingFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedBookingFieldsProtocol(booking_fields=fields)
