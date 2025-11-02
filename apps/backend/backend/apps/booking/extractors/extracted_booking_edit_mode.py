"""
backend.apps.booking.extractors.extracted_booking_edit_mode
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingEditModeProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingEditMode_(Flowable):
    """
    IntroProtocol -> (
        ExtractedBookingEditMode_
    ) -> ExtractedBookingEditModeProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedBookingEditModeProtocol:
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

        if not fields:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text='Input data must not be empty',
            )

        try:
            booking_edit_mode = fields.get('booking_edit_mode')
            return ExtractedBookingEditModeProtocol(
                booking_edit_mode=booking_edit_mode
            )
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(e),
            ) from e


class ExtractedBookingEditMode(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBookingEditMode
    ) -> ExtractedBookingEditModeProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingEditModeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        booking_edit_mode = self._graph_intro.request.get('input', {}).get(
            'booking_edit_mode'
        ) or self._graph_intro.request.get('booking_edit_mode')

        try:
            return ExtractedBookingEditModeProtocol(
                booking_edit_mode=booking_edit_mode
            )
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(e),
            ) from e
