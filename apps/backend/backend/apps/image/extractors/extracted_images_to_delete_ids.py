"""
backend.apps.image.extractors.extracted_images_to_delete_ids
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.image.extractors.protocols import (
    ExtractedImagesToDeleteIdsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedImagesToDeleteIds(Flowable):
    """
    IntroProtocol -> (
        ExtractedImagesToDeleteIds
    ) -> ExtractedImagesToDeleteIdsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedImagesToDeleteIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            images_to_delete_ids = fields.get('images_to_delete_ids', [])
        except (TypeError, AttributeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedImagesToDeleteIdsProtocol(
                images_to_delete_ids=images_to_delete_ids
            )
