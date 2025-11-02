"""
backend.apps.image.extractors.extracted_images_to_update_ids
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.image.extractors.protocols import (
    ExtractedImagesToUpdateIdsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedImagesToUpdateIds(Flowable):
    """
    IntroProtocol -> (
        ExtractedImagesToUpdateIds
    ) -> ExtractedImagesToUpdateIdsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedImagesToUpdateIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            images_to_delete_ids = fields.get('images_to_delete_ids', [])
            images_ids = fields.get('images_ids', [])
        except (TypeError, AttributeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedImagesToUpdateIdsProtocol(
                images_to_delete_ids=images_to_delete_ids,
                images_ids=images_ids,
            )
