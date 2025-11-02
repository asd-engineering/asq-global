"""
backend.apps.account.extractors.extracted_account_registration_fields
"""

from phonenumbers import NumberParseException
from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.account.extractors.protocols import (
    ExtractedAccountRegistrationFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedAccountRegistrationFields(Flowable):
    """
    IntroProtocol -> (
        ExtractedAccountRegistrationFields
    ) -> ExtractedAccountRegistrationFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedAccountRegistrationFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__, error_text=str(exc)
            ) from exc
        else:
            try:
                return ExtractedAccountRegistrationFieldsProtocol(
                    account_registration_fields=fields
                )
            except ValidationError as exc:
                errors = exc.errors()
                for error in errors:
                    if error.get('type') == 'value_error.phonenumber':
                        raise exceptions.JsonBadRequest(
                            error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                            entity='phone',
                            error_key='phone.validation',
                            error_meta={'fields': fields},
                        ) from exc

                    if 'code_injection' in error.get('msg'):
                        raise exceptions.JsonBadRequest(
                            error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                            entity=self.__class__.__name__,
                            error_key=error.get('msg'),
                            error_meta={'fields': fields},
                        ) from exc
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.VALIDATION,
                    entity=self.__class__.__name__,
                    error_meta={'fields': fields},
                ) from exc
            except (NumberParseException, ValueError) as exc:
                raise exceptions.JsonBadRequest(
                    error_type=exceptions.ErrorTypes.FIELD_VALIDATION,
                    entity='phone',
                    error_key='phone.parsing_error',
                    error_meta={'fields': fields},
                ) from exc
