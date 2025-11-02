"""
backend.apps.booking_account.extractors.extracted_booking_payer_details
"""

from phonenumbers import NumberParseException
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking_account.extractors.protocols import (
    ExtractedBookingPayerDetailsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingPayerDetails(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBookingPayerDetails
    ) -> ExtractedBookingPayerDetailsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingPayerDetailsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        payer_fields = self._graph_intro.request.get('input')

        try:
            return ExtractedBookingPayerDetailsProtocol(
                payer_details=payer_fields
            )
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if error.get('type') == 'value_error.phonenumber':
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity='phone',
                        error_key='phone.validation',
                        error_meta={'fields': payer_fields},
                    ) from exc
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                        entity=self.__class__.__name__,
                        error_key=error.get('msg'),
                        error_meta={'fields': payer_fields},
                    ) from exc
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_meta={'fields': payer_fields},
            ) from exc
        except (NumberParseException, ValueError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                entity='phone',
                error_key='phone.parsing_error',
                error_meta={'fields': payer_fields},
            ) from exc
