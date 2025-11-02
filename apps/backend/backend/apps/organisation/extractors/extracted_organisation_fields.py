"""
backend.apps.organisation.extractors.extracted_organisation_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationFieldsProtocol,
)
from backend.apps.organisation.validators.models import (
    PublicOrganisationInputModel,
    PrivateOrganisationInputModel,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedOrganisationFields(Flowable):
    """
    IntroProtocol -> (
        ExtractedOrganisationFields
    ) -> ExtractedOrganisationFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedOrganisationFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        is_organisation_public = self._kwargs.get('is_public')
        if is_organisation_public is None:
            raise exceptions.ProcessingError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity='organisation',
                error_text='Organisation type is missing in the ExtractedOrganisationFields component',
            )

        try:
            fields = await self._intro.request.json()
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        # validate the fields depending on the organisation type
        validator = (
            PublicOrganisationInputModel
            if is_organisation_public
            else PrivateOrganisationInputModel
        )
        try:
            validator.model_validate(fields)
        except ValidationError as exc:
            raise exceptions.RequestDataError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity='organisation',
                error_key='vat_number_incorrect',
                error_text=str(exc),
                error_meta={'vat_number': fields.get('vat_number')},
            ) from exc
        else:
            return ExtractedOrganisationFieldsProtocol(
                organisation_fields=fields
            )
