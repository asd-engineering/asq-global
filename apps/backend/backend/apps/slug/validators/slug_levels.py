"""
backend.apps.slug.validators.slug_levels
"""

from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol
from backend.apps.slug.validators.protocols import SlugLevelsProtocol
from backend.reflow import Flowable


class SlugLevels(Flowable):
    """
    ExtractedSlugLevelsProtocol -> ( SlugLevels ) -> SlugLevelsProtocol
    """

    # Inputs
    _extracted_slug_levels: ExtractedSlugLevelsProtocol

    async def output(self) -> SlugLevelsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._extracted_slug_levels.slug_fields
        return SlugLevelsProtocol(slug=fields)
