"""
backend.apps.venue.extractors.extracted_venue_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.venue.extractors.protocols import (
    ExtractedVenueCreationFieldsProtocol,
    ExtractedVenueUpdatingFieldsProtocol,
)
from backend.apps.venue.validators.models import VenueInputModel
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedVenueCreationFields(Flowable):
    """
    IntroProtocol -> ( ExtractedVenueCreationFields ) -> ExtractedVenueCreationFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedVenueCreationFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except AttributeError as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            try:
                return ExtractedVenueCreationFieldsProtocol(
                    venue_fields=VenueInputModel(**fields)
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


class ExtractedVenueUpdatingFields(Flowable):
    """
    IntroProtocol -> ( ExtractedVenueUpdatingFields ) -> ExtractedVenueUpdatingFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedVenueUpdatingFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except AttributeError as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            try:
                return ExtractedVenueUpdatingFieldsProtocol(
                    venue_fields=fields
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
