"""
backend.apps.space.extractors.extracted_space_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceFieldsProtocol,
)
from backend.apps.space.validators.models import SpaceInputModel
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSpaceFields(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceFields ) -> ExtractedSpaceFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('input', {})

        try:
            return ExtractedSpaceFieldsProtocol(
                space_fields=SpaceInputModel(**fields)
            )
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='code_injection',
            ) from e
