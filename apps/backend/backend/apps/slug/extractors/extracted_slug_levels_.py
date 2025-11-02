"""
backend.apps.slug.extractors.extracted_slug_levels_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedSlugLevels_(Flowable):
    """
    IntroProtocol -> ( ExtractedSlugLevels_) ->
        ExtractedSlugLevelsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedSlugLevelsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except AttributeError as exc:
            raise exceptions.MethodNotAllowedError(
                entity=self.__class__.__name__,
                error_meta={'request_method': self._intro.request.method},
            ) from exc

        return ExtractedSlugLevelsProtocol(slug_fields=fields)
