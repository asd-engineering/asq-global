"""
backend.apps.space.extractors.extracted_space_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.reflow import Flowable


class ExtractedSpaceId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedSpaceId ) -> ExtractedSpaceIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSpaceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        space_id = (
            request.get('space_id')
            or context.get('space_id')
            or request.get('input', {}).get('space_id')
        )

        return ExtractedSpaceIdProtocol(space_id=space_id)
