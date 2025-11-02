"""
backend.apps.search.extractors.extracted_search_location
"""

from json import JSONDecodeError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.search.extractors.protocols import (
    ExtractedSearchLocationProtocol,
)
from backend.reflow import Flowable


class ExtractedSearchLocation(Flowable):
    """
    IntroProtocol -> (
        ExtractedSearchLocation
    ) -> ExtractedSearchLocationProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedSearchLocationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            request_body = await self._intro.request.json()
        except (AttributeError, TypeError, JSONDecodeError):
            request_body = {}

        location_filter = request_body.get('search', {}).get('location')

        return ExtractedSearchLocationProtocol(location_filter=location_filter)
