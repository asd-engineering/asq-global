"""
backend.apps.venue_service.extractors.extracted_venue_service_id_
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.venue_service.extractors.protocols import (
    ExtractedVenueServiceIdProtocol,
)
from backend.reflow import Flowable


class ExtractedVenueServiceId_(Flowable):
    """
    IntroProtocol -> (
        ExtractedVenueServiceId_
    ) -> ExtractedVenueServiceIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedVenueServiceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        venue_service_id = self._intro.request.match_info.get(
            'venue_service_id'
        ) or (await self._intro.request.json()).get('venue_service_id')

        return ExtractedVenueServiceIdProtocol(
            venue_service_id=venue_service_id
        )
