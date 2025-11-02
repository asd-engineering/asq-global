"""
backend.apps.space.extractors.extracted_spaces_availability_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpacesAvailabilityFieldsProtocol,
)
from backend.apps.space.validators.models import SpacesAvailabilityInputModel
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpacesAvailabilityFields(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpacesAvailabilityFields ) -> ExtractedSpacesAvailabilityFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpacesAvailabilityFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('input')

        try:
            return ExtractedSpacesAvailabilityFieldsProtocol(
                availability_fields=SpacesAvailabilityInputModel(**fields)
            )
        except ValidationError as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_meta={'fields': fields},
                error_text=str(exc),
                error_type=exceptions.ErrorTypes.VALIDATION,
                error_key='availability_management.non_working_day_selected',
            ) from exc
