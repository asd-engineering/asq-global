"""
backend.apps.space.extractors.extracted_space_fields
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol

from backend.reflow import Flowable


class ExtractedSlugLevels(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSlugLevels ) -> ExtractedSlugLevelsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSlugLevelsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        slug = self._graph_intro.request.get('slug', '')
        fields = {'slug': slug}
        return ExtractedSlugLevelsProtocol(slug_fields=fields)
