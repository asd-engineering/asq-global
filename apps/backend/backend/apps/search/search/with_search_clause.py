"""
backend.apps.search.search.with_search_clause
"""

from backend.apps.search.extractors.protocols import (
    ExtractedSearchLocationProtocol,
)
from backend.apps.search.search.protocols import SearchClauseProtocol
from backend.main import settings
from backend.reflow import Flowable


class WithSearchClause(Flowable):
    """
    ExtractedSearchLocationProtocol -> ( WithSearchClause ) -> SearchClauseProtocol
    """

    # Inputs
    _extracted_search_location: ExtractedSearchLocationProtocol

    async def output(self) -> SearchClauseProtocol:
        """
        Producing strongly typed output for other step-components
        """

        longitude = None
        latitude = None

        if self._extracted_search_location.location_filter:
            longitude = (
                self._extracted_search_location.location_filter.longitude
            )
            latitude = self._extracted_search_location.location_filter.latitude

        return SearchClauseProtocol(
            longitude=longitude,
            latitude=latitude,
            distance=settings.SEARCH_DISTANCE,
        )
