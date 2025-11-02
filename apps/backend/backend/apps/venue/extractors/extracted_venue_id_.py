"""
backend.apps.venue.extractors.extracted_venue_id_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.reflow import Flowable


class ExtractedVenueId_(Flowable):
    """
    IntroProtocol -> ( ExtractedVenueId_ ) -> ExtractedVenueIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedVenueIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if venue_id_query_arg := self._intro.request.match_info.get(
            'venue_id'
        ):
            venue_id = venue_id_query_arg
        else:
            fields = await self._intro.request.json()
            venue_id = fields.get('venue_id')

        return ExtractedVenueIdProtocol(venue_id=venue_id)
