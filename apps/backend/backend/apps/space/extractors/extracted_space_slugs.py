"""
backend.apps.space.extractors.extracted_space_slugs
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceSlugsProtocol
from backend.reflow import Flowable


class ExtractedSpaceSlugs(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceSlugs ) -> ExtractedSpaceSlugsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceSlugsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        space_slugs = (
            request.get('space_slugs') or context.get('space_slugs') or []
        )

        return ExtractedSpaceSlugsProtocol(space_slugs=space_slugs)
