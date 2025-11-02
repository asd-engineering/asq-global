"""
backend.apps.venue_service.extractors.extracted_venue_service_id
"""

from backend.reflow import Flowable
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServiceIdProtocol,
)


class ExtractedVenueServiceId(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedVenueServiceId
    ) -> ExtractedVenueServiceIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedVenueServiceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        context = self._graph_intro.context

        venue_service_id = request.get('venue_service_id') or context.get(
            'venue_service_id'
        )

        return ExtractedVenueServiceIdProtocol(
            venue_service_id=venue_service_id
        )
