"""
backend.apps.venue.extractors.extracted_venue_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable


class ExtractedVenueId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedVenueId ) -> ExtractedVenueIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedVenueIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context

        venue_id_in_request = request.get('venue_id')
        venue_id_in_request_input = request.get('input', {}).get('venue_id')
        venue_id_in_context = context.get('venue_id')
        venue_id = (
            venue_id_in_request
            or venue_id_in_request_input
            or venue_id_in_context
        )
        return ExtractedVenueIdProtocol(venue_id=venue_id)
