"""
backend.apps.space.extractors.extracted_space_ids
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdsProtocol
from backend.reflow import Flowable


class ExtractedSpaceIds(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceIds ) -> ExtractedSpaceIdsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        space_ids = request.get('space_ids') or context.get('space_ids') or []

        return ExtractedSpaceIdsProtocol(space_ids=space_ids)
