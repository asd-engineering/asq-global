"""
backend.apps.tag.extractors.extracted_tag_ids
"""

from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.tag.extractors.protocols import ExtractedTagIdsProtocol


class ExtractedTagIds(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedTagIds
    ) -> ExtractedTagIdsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedTagIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        tag_ids = request.get('tag_ids', []) or context.get('tag_ids', [])

        return ExtractedTagIdsProtocol(tag_ids=tag_ids)
