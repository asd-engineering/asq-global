"""
backend.apps.space.extractors.extracted_venue_spaces_request
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space.extractors.protocols import (
    ExtractedVenueSpacesRequestProtocol,
)
from backend.reflow import Flowable


class ExtractedVenueSpacesRequest(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedVenueSpacesRequest ) -> ExtractedVenueSpacesRequestProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedVenueSpacesRequestProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request
        venue_id = fields.get('venue_id')
        show_all_spaces = fields.get('show_all_spaces')
        return ExtractedVenueSpacesRequestProtocol(
            venue_id=venue_id, show_all_spaces=show_all_spaces
        )
