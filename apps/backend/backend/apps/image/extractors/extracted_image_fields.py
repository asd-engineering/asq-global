"""
backend.apps.image.extractors.extracted_image_fields
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.image.extractors.protocols import (
    ExtractedImageFieldsProtocol,
)
from backend.apps.image.types import ImageEntityTypes
from backend.apps.image.validators.models import ImageFieldsInputModel
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedImageFields(Flowable):
    """
    IntroProtocol -> ( ExtractedImageFields ) -> ExtractedImageFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedImageFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.post()
            fields = dict(fields)
            if not fields:
                fields = await self._intro.request.json()
        except (TypeError, AttributeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            fields.pop('image', None)
            return ExtractedImageFieldsProtocol(image_fields=fields)


class ExtractedFeedbackImageType(Flowable):
    """
    ( ExtractedFeedbackImageType ) -> ExtractedImageFieldsProtocol
    """

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """
        return True

    async def output(self) -> ExtractedImageFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return ExtractedImageFieldsProtocol(
            image_fields=ImageFieldsInputModel.model_validate(
                {
                    'entity_type': ImageEntityTypes.FEEDBACK,
                }
            )
        )
