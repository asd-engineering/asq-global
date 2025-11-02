"""
backend.tests.search.test_signals
"""

import http

import pytest
from backend.apps.base.protocols import OutroProtocol
from backend.apps.search.models import SearchSimilaritiesModel
from backend.apps.search.signals.found import Found
from backend.apps.search.stores.protocols import (
    FoundLocationsProtocol,
    SearchHistogramProtocol,
    SimilaritySuggestionsProtocol,
)


@pytest.mark.asyncio
class TestFoundSignal:
    async def test_found_signal(self):
        signal_ = Found()

        found_locations_protocol = FoundLocationsProtocol(hits=[])
        signal_.input(found_locations_protocol)
        assert not signal_.is_active()

        similarity_suggestions_protocol = SimilaritySuggestionsProtocol(
            similarities=SearchSimilaritiesModel(
                cities=[],
                regions=[],
                spaces=[],
                venues=[],
            )
        )
        signal_.input(similarity_suggestions_protocol)
        assert not signal_.is_active()

        search_histogram_protocol = SearchHistogramProtocol(
            available_filters={}, price_histogram={}
        )
        signal_.input(search_histogram_protocol)
        assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, OutroProtocol)
        assert result.is_ready
        assert result.response.status == http.HTTPStatus.OK
