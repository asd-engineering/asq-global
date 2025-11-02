"""
backend.apps.booking.extractors.extracted_booking_meeting_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingMeetingFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingMeetingFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBookingMeetingFields
    ) -> ExtractedBookingMeetingFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingMeetingFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        booking_meeting_fields = self._graph_intro.request.get('input')

        try:
            return ExtractedBookingMeetingFieldsProtocol(
                booking_meeting_fields=booking_meeting_fields
            )
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='code_injection',
                    ) from exc
                raise exc
            raise exc
