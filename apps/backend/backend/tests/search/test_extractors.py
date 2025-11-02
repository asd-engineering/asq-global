"""
backend.tests.search.test_extractors
"""

import http

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.search.extractors.extracted_search_location import (
    ExtractedSearchLocation,
)
from backend.apps.search.extractors.extracted_filters import ExtractedFilters
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.extractors.protocols import (
    ExtractedSearchLocationProtocol,
)
from backend.apps.search.models import SearchSimilaritiesModel
from backend.apps.search.signals.found import Found
from backend.apps.search.stores.protocols import (
    FoundLocationsProtocol,
    SearchHistogramProtocol,
    SimilaritySuggestionsProtocol,
)


@pytest.mark.asyncio
class TestExtractedSearchLocation:
    @staticmethod
    def _get_intro_protocol(has_location=True):
        def json_():
            return {
                'search': {
                    'location': {
                        'latitude': 52.1208597999999,
                        'longitude': 4.9974918999999999,
                    }
                }
            }

        req = make_mocked_request('POST', '/')

        if has_location:
            req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'has_location',
        [
            # Location filter is set
            True,
            # Location filter is not set (empty)
            False,
        ],
    )
    async def test_extracted_search_location(self, has_location):
        extracted_search_location = ExtractedSearchLocation()

        intro_protocol = self._get_intro_protocol(has_location)
        extracted_search_location.input(intro_protocol)
        assert extracted_search_location.is_active()

        result = await extracted_search_location.output()
        assert isinstance(result, ExtractedSearchLocationProtocol)
        if has_location:
            assert result.location_filter.latitude
            assert result.location_filter.longitude
        else:
            assert not result.location_filter


@pytest.mark.asyncio
class TestExtractedFilters:
    @staticmethod
    def _get_intro_protocol(test_case):
        def json_():
            filters = {
                'price_from': 100.0
                if test_case == 'has_prices_filter'
                else None,
                'price_to': 205.0
                if test_case == 'has_prices_filter'
                else None,
                'slot_from': '2020-05-01 10:00'
                if test_case == 'has_time_slots_filter'
                else None,
                'slot_to': '2020-05-01 12:00'
                if test_case == 'has_time_slots_filter'
                else None,
                'categories': [1, 2, 3]
                if test_case == 'has_categories_filter'
                else None,
                'facilities': [1, 2, 3]
                if test_case == 'has_facilities_filter'
                else None,
                'features': [1, 2, 3]
                if test_case == 'has_features_filter'
                else None,
                'configurations': [1, 2, 3]
                if test_case == 'has_configurations_filter'
                else None,
                'is_direct_booking': test_case == 'has_direct_booking_filter',
                'attendees': 20
                if test_case == 'has_attendees_filter'
                else None,
                'has_favorites_only': True
                if test_case == 'has_favorites_filter'
                else None,
                'collection_slug': '/23458205/some-slug'
                if test_case == 'has_collection_slug_filter'
                else None,
                'has_distance_disabled': True
                if test_case == 'has_distance_filter'
                else None,
                'is_social': True
                if test_case == 'has_venue_type_filter'
                else None,
                'tag': 'some tag'
                if test_case == 'has_venue_tag_filter'
                else None,
            }

            if test_case == 'has_invalid_prices_filter':
                filters['price_from'] = 205.0
                filters['price_to'] = 100.0

            return {'filters': filters}

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_prices_filter',
            'has_invalid_prices_filter',
            'has_time_slots_filter',
            'has_categories_filter',
            'has_facilities_filter',
            'has_features_filter',
            'has_direct_booking_filter',
            'has_attendees_filter',
            'has_configurations_filter',
            'has_favorites_filter',
            'has_collection_slug_filter',
            'has_distance_filter',
            'has_venue_type_filter',
            'has_venue_tag_filter',
        ],
    )
    async def test_extracted_filters(self, test_case):
        extractor = ExtractedFilters()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        if test_case in ('has_invalid_prices_filter',):
            with pytest.raises(ValidationError):
                await extractor.output()
        else:
            result = await extractor.output()
            assert isinstance(result, ExtractedFiltersProtocol)
            assert bool(result.filters.price_from) == (
                test_case == 'has_prices_filter'
            )
            assert bool(result.filters.price_to) == (
                test_case == 'has_prices_filter'
            )
            assert bool(result.filters.slot_from) == (
                test_case == 'has_time_slots_filter'
            )
            assert bool(result.filters.slot_to) == (
                test_case == 'has_time_slots_filter'
            )
            assert bool(result.filters.categories) == (
                test_case == 'has_categories_filter'
            )
            assert bool(result.filters.facilities) == (
                test_case == 'has_facilities_filter'
            )
            assert bool(result.filters.features) == (
                test_case == 'has_features_filter'
            )
            assert bool(result.filters.is_direct_booking) == (
                test_case == 'has_direct_booking_filter'
            )
            assert bool(result.filters.attendees) == (
                test_case == 'has_attendees_filter'
            )
            assert bool(result.filters.collection_slug) == (
                test_case == 'has_collection_slug_filter'
            )
            assert bool(result.filters.configurations) == (
                test_case == 'has_configurations_filter'
            )
            assert bool(result.filters.has_favorites_only) == (
                test_case == 'has_favorites_filter'
            )
            assert bool(result.filters.has_distance_disabled) == (
                test_case == 'has_distance_filter'
            )
            assert bool(result.filters.is_social) == (
                test_case == 'has_venue_type_filter'
            )
            assert bool(result.filters.tag) == (
                test_case == 'has_venue_tag_filter'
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
