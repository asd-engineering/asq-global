"""
backend.apps.account.extractors.extracted_account_update_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.account.extractors.protocols import (
    ExtractedAccountUpdateFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedAccountUpdateFields(Flowable):
    """
    IntroProtocol -> (
        ExtractedAccountUpdateFields
    ) -> ExtractedAccountUpdateFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedAccountUpdateFieldsProtocol:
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

        try:
            return ExtractedAccountUpdateFieldsProtocol(
                account_update_fields=fields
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
