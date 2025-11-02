"""
backend.apps.venue_tag.extractors.extracted_venue_tag
"""

from backend.apps.venue_tag.extractors.protocols import (
    ExtractedVenueTagProtocol,
)
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol


class ExtractedVenueTag(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedVenueTag
    ) -> ExtractedVenueTagProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedVenueTagProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        venue_tag = request.get('tag') or context.get('tag')

        return ExtractedVenueTagProtocol(venue_tag=venue_tag)
