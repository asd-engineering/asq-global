"""
backend.apps.booking.extractors.extracted_booking_cancellation_fields
"""
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingCancellationFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingCancellationFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBookingCancellationFields
    ) -> ExtractedBookingCancellationFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingCancellationFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            reason = self._graph_intro.request.get('cancellation_reason')
            opted_out_as_prospect = self._graph_intro.request.get(
                'opted_out_as_prospect', False
            )
            only_updates = self._graph_intro.request.get('only_updates', False)
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        if not reason:
            raise exceptions.RequestDataError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.cancellation_reason_not_provided',
                error_text='Cancellation reason must be provided',
                error_meta={},
            )

        try:
            return ExtractedBookingCancellationFieldsProtocol(
                reason=reason,
                opted_out_as_prospect=opted_out_as_prospect,
                only_updates=only_updates,
            )
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='code_injection',
            ) from e
