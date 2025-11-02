"""
backend.apps.search.signals.found
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.search.stores.protocols import (
    FoundLocationsProtocol,
    SearchHistogramProtocol,
    SimilaritySuggestionsProtocol,
)
from backend.reflow import Flowable


class Found(Flowable):
    """
    FoundLocationsProtocol |
    SearchHistogramProtocol |
    SimilaritySuggestionsProtocol -> ( Found ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _found_locations: FoundLocationsProtocol
    _search_histogram: SearchHistogramProtocol
    _similarity_suggestions: SimilaritySuggestionsProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = {
            'hits': self._found_locations.hits,
            'available_filters': self._search_histogram.available_filters,
            'price_histogram': self._search_histogram.price_histogram,
            'similarity_suggestions': self._similarity_suggestions.similarities.model_dump()
            if self._similarity_suggestions.similarities
            else None,
        }
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
