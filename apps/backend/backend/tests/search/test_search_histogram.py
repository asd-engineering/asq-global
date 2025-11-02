"""
backend.tests.search.test_search_histogram
"""

import pytest

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.apps.search.search.protocols import SearchClauseProtocol
from backend.apps.search.stores.found_locations import FoundLocations
from backend.apps.search.stores.protocols import SearchHistogramProtocol
from backend.apps.search.stores.search_histogram_constructor import (
    SearchHistogramConstructor,
)
from backend.apps.search.validators.models import FiltersModel
from backend.apps.venue.types import VenueType
from backend.main import settings


@pytest.mark.asyncio
class TestSearchHistogramConstructor:
    @staticmethod
    async def _get_found_venue_spaces_protocol(
        db_protocol_rollback, number_of_found_locations, request
    ):
        found_spaces = FoundLocations(request=request)
        found_spaces.input(db_protocol_rollback)
        found_spaces.input(
            SearchClauseProtocol(
                longitude=4.9041389,
                latitude=52.3675734,
                distance=settings.SEARCH_DISTANCE,
            )
        )
        found_spaces.input(ExtractedFiltersProtocol(filters=FiltersModel()))
        found_spaces.input(
            FilterClauseProtocol(
                join_clause=None,
                where_clause=None,
                is_specified=False,
            )
        )
        result = await found_spaces.output()

        result.hits = result.hits[:number_of_found_locations]
        return result

    @pytest.mark.parametrize(
        'number_of_found_locations',
        list(range(1, 10)),
    )
    async def test_search_histogram_constructor(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        number_of_found_locations,
    ):
        store = SearchHistogramConstructor()

        found_venue_spaces_protocol = (
            await self._get_found_venue_spaces_protocol(
                db_protocol_rollback,
                number_of_found_locations,
                mocked_aiohttp_request,
            )
        )
        store.input(found_venue_spaces_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SearchHistogramProtocol)
        assert hasattr(result, 'available_filters')
        assert hasattr(result, 'price_histogram')

        hits = found_venue_spaces_protocol.hits
        found_spaces = []

        for hit in hits:
            spaces = hit.get('spaces', [])
            if spaces:
                found_spaces.extend(spaces)

        found_spaces_ids = {space['space_id'] for space in found_spaces}
        assert found_spaces
        assert found_spaces_ids

        space_prices = {space['half_day_price'] for space in found_spaces}
        assert (
            min(space_prices)
            == result.price_histogram['min_price']
            == result.available_filters['price_from']
        )
        assert (
            max(space_prices)
            == result.price_histogram['max_price']
            == result.available_filters['price_to']
        )

        space_attendees_minimums = {
            space['attendees']['min_guests']
            for space in found_spaces
            if space.get('attendees')
        }
        space_attendees_maximums = {
            space['attendees']['max_guests']
            for space in found_spaces
            if space.get('attendees')
        }
        assert (
            min(space_attendees_minimums)
            == result.available_filters['attendees_from']
        )
        assert (
            max(space_attendees_maximums)
            == result.available_filters['attendees_to']
        )


FOUND_SPACES = [
    {
        'space_id': 318,
        'space_name': 'Kerk van Obergum #15902',
        'space_url': '/R01TOEu7/kerk-van-obergum/102',
        'booking_type': 'MANUAL',
        'images': ['https://media.asq.global/examples/space/7_iG9adrgvj.jfif'],
        'activities': [5],
        'configurations': [4, 1],
        'facilities': [1, 6, 8, 9, 15],
        'favorite': None,
        'features': [10, 12, 2, 1],
        'half_day_price': 177,
        'is_available': None,
        'attendees': {'min_guests': 7, 'max_guests': 22},
        'is_afterpay_allowed': False,
    },
    {
        'space_id': 317,
        'space_name': 'Kerk van Obergum #15901',
        'space_url': '/R01TOEu7/kerk-van-obergum/101',
        'booking_type': 'DIRECT',
        'images': ['https://media.asq.global/examples/space/7_iG9adrgvj.jfif'],
        'activities': [4, 1, 2, 3],
        'configurations': [7, 8, 4],
        'facilities': [1, 6, 8, 9, 15],
        'favorite': None,
        'features': [5, 2, 7, 10, 4, 9],
        'half_day_price': 113,
        'is_available': None,
        'attendees': {'min_guests': 11, 'max_guests': 32},
        'is_afterpay_allowed': True,
    },
]

HITS = [
    {
        'spaces': FOUND_SPACES,
        'venue_type': VenueType.BUSINESS.value,
    }
]


@pytest.mark.asyncio
@pytest.mark.parametrize('empty_input', [False, True])
async def test_histogram_attendees_range_method(empty_input):
    store = SearchHistogramConstructor()

    min_value, max_value = store._calculate_attendees_range(
        [] if empty_input else FOUND_SPACES
    )

    if empty_input:
        assert min_value is None
        assert max_value is None
    else:
        seats = set()
        for space in FOUND_SPACES:
            seats.add(space['attendees']['min_guests'])
            seats.add(space['attendees']['max_guests'])

        assert min_value == min(seats, default=None)
        assert max_value == max(seats, default=None)


@pytest.mark.asyncio
@pytest.mark.parametrize('empty_input', [False, True])
async def test_histogram_price_range_method(empty_input):
    store = SearchHistogramConstructor()

    min_price, max_price = store._calculate_price_range(
        [] if empty_input else FOUND_SPACES
    )

    if empty_input:
        assert min_price is None
        assert max_price is None
    else:
        assert min_price == 113
        assert max_price == 177


@pytest.mark.asyncio
@pytest.mark.parametrize('empty_input', [False, True])
async def test_histogram_direct_booking_type_method(empty_input):
    store = SearchHistogramConstructor()

    has_direct_bookings = store._define_direct_booking_type(
        [] if empty_input else FOUND_SPACES
    )

    assert has_direct_bookings != empty_input


@pytest.mark.asyncio
@pytest.mark.parametrize('has_social_venues', [False, True])
async def test_histogram_social_venue_type_method(has_social_venues):
    store = SearchHistogramConstructor()

    venues = HITS.copy()
    if has_social_venues:
        venues[0]['venue_type'] = VenueType.SOCIAL.value

    has_value = store._define_social_venue_type(venues)

    assert has_value == has_social_venues


@pytest.mark.asyncio
@pytest.mark.parametrize('empty_input', [False, True])
async def test_histogram_post_payment_method(empty_input):
    store = SearchHistogramConstructor()

    has_post_payment_spaces = store._define_post_payment_locations(
        [] if empty_input else FOUND_SPACES
    )

    assert has_post_payment_spaces != empty_input


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'empty_input,filter_name,expected_list',
    [
        # Empty input
        (True, 'facilities', []),
        # Categories filter
        (False, 'activities', [1, 2, 3, 4, 5]),
        # Configurations filter
        (False, 'configurations', [1, 4, 7, 8]),
        # Facilities filter
        (False, 'facilities', [1, 6, 8, 9, 15]),
        # Features filter
        (False, 'features', [1, 2, 4, 5, 7, 9, 10, 12]),
        # Invalid filter name
        (False, 'invalid_filter', []),
    ],
)
async def test_histogram_available_filters_method(
    empty_input, filter_name, expected_list
):
    store = SearchHistogramConstructor()

    availability_list = store._get_available_filters(
        [] if empty_input else FOUND_SPACES, filter_name
    )

    if empty_input:
        assert not bool(availability_list)
    else:
        assert availability_list == expected_list
