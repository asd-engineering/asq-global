"""
backend.apps.image.extractors.extracted_images_ids_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.image.extractors.protocols import ExtractedImagesIdsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedImagesIds_(Flowable):
    """
    IntroProtocol -> ( ExtractedImagesIds_ ) -> ExtractedImagesIdsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedImagesIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            images_ids = fields.get('images_ids', [])
        except (TypeError, AttributeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedImagesIdsProtocol(images_ids=images_ids)
