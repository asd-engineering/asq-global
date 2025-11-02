"""
backend.tests.search.test_filters
"""

import pytest
from buildpg import V, funcs
from pydantic import ValidationError

from backend.apps.search.extractors.protocols import (
    ExtractedFiltersProtocol,
    ExtractedSearchLocationProtocol,
)
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.apps.search.filters.with_categories_clause import (
    WithCategoriesClause,
)
from backend.apps.search.filters.with_collection_clause import (
    WithCollectionClause,
)
from backend.apps.search.filters.with_configurations_clause import (
    WithConfigurationsClause,
)
from backend.apps.search.filters.with_direct_booking_clause import (
    WithDirectBookingClause,
)
from backend.apps.search.filters.with_facilities_clause import (
    WithFacilitiesClause,
)
from backend.apps.search.filters.with_favorites_clause import (
    WithFavoritesClause,
)
from backend.apps.search.filters.with_features_clause import WithFeaturesClause
from backend.apps.search.filters.with_filters_clause import WithFiltersClause
from backend.apps.search.filters.with_search_input_clause import (
    WithSearchInputClause,
)
from backend.apps.search.filters.with_social_venue_clause import (
    WithSocialVenueClause,
)
from backend.apps.search.filters.with_post_payment_clause import (
    WithPostPaymentClause,
)
from backend.apps.search.filters.with_prices_clause import WithPricesClause
from backend.apps.search.filters.with_seats_clause import WithSeatsClause
from backend.apps.search.filters.with_slots_clause import WithSlotsClause
from backend.apps.search.search.protocols import SearchClauseProtocol
from backend.apps.search.search.with_search_clause import WithSearchClause
from backend.apps.search.stores.found_locations import FoundLocations
from backend.apps.search.stores.protocols import FoundLocationsProtocol
from backend.apps.search.validators.models import (
    FiltersModel,
    SearchLocationModel,
)
from backend.main import settings


@pytest.fixture
async def _venue(db_connected_protocol):
    conn = db_connected_protocol.connection
    yield await conn.fetchrow(
        """
        with _category_ids as (
            select  sc.space_id
            ,       sc.category_id
            from    space_category as sc
        )
        select      v.venue_id
        ,           g.latitude
        ,           g.longitude
        ,           array_to_json(array_agg(_c.category_id)) as category_ids
        ,           min(s.half_day_price) as min_price
        ,           max(s.half_day_price) as max_price
        from        venue as v
        left join   geo as g on v.geo_id = g.geo_id
        join        space as s on s.venue_id = v.venue_id
        join        _category_ids as _c on _c.space_id = s.space_id
        where       g.latitude is not null
        and         g.longitude is not null
        and         v.is_active
        group by    v.venue_id, g.geo_id
        limit       1;
        """
    )


@pytest.fixture
async def _valid_filters_protocol(_venue):
    filters = {
        'slot_from': '2020-05-01 10:00',
        'slot_to': '2020-05-01 12:00',
        'price_from': _venue.get('min_price'),
        'price_to': _venue.get('max_price'),
        'facilities': [277, 2],
        'features': [8, 12],
        'attendees': 10,
        'configurations': [8, 9],
        'categories': _venue.get('category_ids'),
        'is_direct_booking': False,
    }

    return ExtractedFiltersProtocol(filters=FiltersModel(**filters))


@pytest.fixture
def _empty_arrays_in_filters_protocol():
    filters = {
        'slot_from': '2020-05-01 10:00',
        'slot_to': '2020-05-01 12:00',
        'price_from': 160.0,
        'price_to': 180.0,
        'facilities': [],
        'features': [],
        'attendees': 10,
        'configurations': [],
        'categories': [],
        'is_direct_booking': False,
    }

    return ExtractedFiltersProtocol(filters=FiltersModel(**filters))


@pytest.fixture
def _valid_filters_without_slots_protocol():
    return ExtractedFiltersProtocol(filters=FiltersModel())


@pytest.fixture
async def _categories_filter_clause_protocol(_valid_filters_protocol):
    with_categories_clause = WithCategoriesClause()

    with_categories_clause.input(_valid_filters_protocol)
    return await with_categories_clause.output()


@pytest.fixture
async def _empty_categories_filter_clause_protocol(
    _empty_arrays_in_filters_protocol,
):
    with_categories_clause = WithCategoriesClause()

    with_categories_clause.input(_empty_arrays_in_filters_protocol)
    return await with_categories_clause.output()


@pytest.fixture
async def _empty_facilities_filter_clause_protocol(
    _empty_arrays_in_filters_protocol,
):
    with_facilities_clause = WithFacilitiesClause()

    with_facilities_clause.input(_empty_arrays_in_filters_protocol)
    return await with_facilities_clause.output()


@pytest.fixture
async def _empty_features_filter_clause_protocol(
    _empty_arrays_in_filters_protocol,
):
    with_features_clause = WithFeaturesClause()

    with_features_clause.input(_empty_arrays_in_filters_protocol)
    return await with_features_clause.output()


@pytest.fixture
async def _empty_configurations_filter_clause_protocol(
    _empty_arrays_in_filters_protocol,
):
    with_configurations_clause = WithConfigurationsClause()

    with_configurations_clause.input(_empty_arrays_in_filters_protocol)
    return await with_configurations_clause.output()


@pytest.fixture
async def _with_filters_clause_protocol(_categories_filter_clause_protocol):
    with_filters_clause = WithFiltersClause()

    with_filters_clause.input(_categories_filter_clause_protocol)
    return await with_filters_clause.output()


@pytest.fixture
async def _with_empty_arrays_in_filters_clause_protocol(
    _empty_categories_filter_clause_protocol,
    _empty_facilities_filter_clause_protocol,
    _empty_features_filter_clause_protocol,
    _empty_configurations_filter_clause_protocol,
):
    with_filters_clause = WithFiltersClause()

    with_filters_clause.input(_empty_categories_filter_clause_protocol)
    with_filters_clause.input(_empty_facilities_filter_clause_protocol)
    with_filters_clause.input(_empty_features_filter_clause_protocol)
    with_filters_clause.input(_empty_configurations_filter_clause_protocol)

    return await with_filters_clause.output()


@pytest.mark.asyncio
class TestWithPricesClause:
    @staticmethod
    def _get_valid_filters_protocol(has_prices_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                price_from=100.0 if has_prices_specified else None,
                price_to=200.0 if has_prices_specified else None,
            )
        )

    @pytest.mark.parametrize('has_prices_specified', [True, False])
    async def test_with_prices_clause(self, has_prices_specified):
        filter_ = WithPricesClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_prices_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()

        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_prices_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_prices_specified


@pytest.mark.asyncio
class TestWithFacilitiesClause:
    @staticmethod
    def _get_valid_filters_protocol(has_facilities_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                facilities=[1, 2, 3] if has_facilities_specified else None,
            )
        )

    @pytest.mark.parametrize('has_facilities_specified', [True, False])
    async def test_with_facilities_clause(self, has_facilities_specified):
        filter_ = WithFacilitiesClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_facilities_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_facilities_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_facilities_specified


@pytest.mark.asyncio
class TestWithFeaturesClause:
    @staticmethod
    def _get_valid_filters_protocol(has_features_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                features=[1, 2, 3] if has_features_specified else None,
            )
        )

    @pytest.mark.parametrize('has_features_specified', [True, False])
    async def test_with_features_clause(self, has_features_specified):
        filter_ = WithFeaturesClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_features_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_features_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_features_specified


@pytest.mark.asyncio
class TestWithSeatsClause:
    @staticmethod
    def _get_valid_filters_protocol(seats):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                attendees=seats or None,
            )
        )

    @pytest.mark.parametrize(
        'seats', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50, None]
    )
    async def test_with_seats_clause(self, seats):
        filter_ = WithSeatsClause()

        valid_filters_protocol = self._get_valid_filters_protocol(seats)
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == bool(seats)
        assert bool(result.join_clause) == bool(seats)
        assert bool(result.where_clause) == bool(seats)

        if seats:
            if seats == 50:
                assert result.where_clause == V('sco_.max_guests') >= seats
            else:
                assert result.where_clause == funcs.AND(
                    V('sco_.min_guests') <= seats,
                    V('sco_.max_guests') >= seats,
                    V('sco_.max_guests') <= seats + 10,
                )


@pytest.mark.asyncio
class TestWithConfigurationsClause:
    @staticmethod
    def _get_valid_filters_protocol(has_configurations_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                configurations=[1, 2, 3]
                if has_configurations_specified
                else None,
            )
        )

    @pytest.mark.parametrize('has_configurations_specified', [True, False])
    async def test_with_configurations_clause(
        self, has_configurations_specified
    ):
        filter_ = WithConfigurationsClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_configurations_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_configurations_specified
        assert bool(result.join_clause) == has_configurations_specified
        assert bool(result.where_clause) == has_configurations_specified


@pytest.mark.asyncio
class TestWithPostPaymentClause:
    @staticmethod
    def _get_valid_filters_protocol(has_post_payment_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                is_post_payment=has_post_payment_specified,
            )
        )

    @pytest.mark.parametrize('has_post_payment_specified', [True, False, None])
    async def test_with_post_payment_clause(self, has_post_payment_specified):
        filter_ = WithPostPaymentClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_post_payment_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert result.is_specified == (has_post_payment_specified is not None)
        assert not result.join_clause
        assert bool(result.where_clause) == (
            has_post_payment_specified is not None
        )


@pytest.mark.asyncio
class TestWithCategoriesClause:
    @staticmethod
    def _get_valid_filters_protocol(has_categories_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                categories=[1, 2, 3] if has_categories_specified else None,
            )
        )

    @pytest.mark.parametrize('has_categories_specified', [True, False])
    async def test_with_category_clause(self, has_categories_specified):
        filter_ = WithCategoriesClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_categories_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_categories_specified
        assert bool(result.join_clause) == has_categories_specified
        assert bool(result.where_clause) == has_categories_specified


@pytest.mark.asyncio
class TestWithSlotsClause:
    @staticmethod
    def _get_valid_filters_protocol(has_slots_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                slot_from='2020-05-01 10:00' if has_slots_specified else None,
                slot_to='2020-05-01 12:00' if has_slots_specified else None,
            )
        )

    @pytest.mark.parametrize('has_slots_specified', [True, False])
    async def test_with_slots_clause(self, has_slots_specified):
        filter_ = WithSlotsClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_slots_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_slots_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_slots_specified


@pytest.mark.asyncio
class TestWithDirectBookingClause:
    @staticmethod
    def _get_valid_filters_protocol(has_booking_type_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                is_direct_booking=True if has_booking_type_specified else None,
            )
        )

    @pytest.mark.parametrize('has_booking_type_specified', [True, False])
    async def test_direct_booking_clause(self, has_booking_type_specified):
        filter_ = WithDirectBookingClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_booking_type_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_booking_type_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_booking_type_specified


@pytest.mark.asyncio
class TestWithVenueTypeClause:
    @staticmethod
    def _get_valid_filters_protocol(has_venue_type_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                is_social=True if has_venue_type_specified else None,
            )
        )

    @pytest.mark.parametrize('has_venue_type_specified', [True, False])
    async def test_with_social_venue_clause(self, has_venue_type_specified):
        filter_ = WithSocialVenueClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_venue_type_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_venue_type_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_venue_type_specified


@pytest.mark.asyncio
class TestWithCollectionClause:
    @staticmethod
    def _get_valid_filters_protocol(has_collection_slug_specified):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                collection_slug='/257972/some-slug'
                if has_collection_slug_specified
                else None,
            )
        )

    @pytest.mark.parametrize('has_collection_slug_specified', [True, False])
    async def test_with_collection_clause(self, has_collection_slug_specified):
        filter_ = WithCollectionClause()

        valid_filters_protocol = self._get_valid_filters_protocol(
            has_collection_slug_specified
        )
        filter_.input(valid_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == has_collection_slug_specified
        assert not result.join_clause
        assert bool(result.where_clause) == has_collection_slug_specified


@pytest.mark.asyncio
class TestWithFiltersClause:
    @staticmethod
    async def _get_filter_clause_protocol(
        has_join_specified, has_where_specified, request, account
    ):
        join_clause = None
        where_clause = None

        if has_join_specified and not has_where_specified:
            request['account'] = account
            clause = WithFavoritesClause(request=request)
            clause.input(
                ExtractedFiltersProtocol(
                    filters=FiltersModel(has_favorites_only=True)
                )
            )
            result = await clause.output()
            join_clause = result.join_clause

        if has_where_specified and not has_join_specified:
            clause = WithDirectBookingClause()
            clause.input(
                ExtractedFiltersProtocol(
                    filters=FiltersModel(is_direct_booking=True)
                )
            )
            result = await clause.output()
            where_clause = result.where_clause

        if has_join_specified and has_where_specified:
            clause = WithCategoriesClause()
            clause.input(
                ExtractedFiltersProtocol(
                    filters=FiltersModel(categories=[1, 2])
                )
            )
            result = await clause.output()
            join_clause = result.join_clause
            where_clause = result.where_clause

        is_specified = bool(join_clause) or bool(where_clause)
        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )

    @pytest.mark.parametrize(
        'has_join_specified,has_where_specified',
        [
            # Has only join specified
            (True, False),
            # Has only where specified
            (False, True),
            # Has both join and where specified
            (True, True),
            # No clauses specified
            (False, False),
        ],
    )
    async def test_with_filters_clause(
        self,
        has_join_specified,
        has_where_specified,
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        filter_ = WithFiltersClause()

        filter_clause_protocol = await self._get_filter_clause_protocol(
            has_join_specified,
            has_where_specified,
            mocked_aiohttp_request,
            account_protocol.account,
        )
        filter_.input(filter_clause_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert (
            bool(result.is_specified) == has_join_specified
            or has_where_specified
        )
        assert bool(result.join_clause) == has_join_specified
        assert bool(result.where_clause) == has_where_specified


@pytest.mark.asyncio
class TestFoundLocations:
    async def test_search_fail_with_inconsistent_prices(self):
        with pytest.raises(ValidationError):
            ExtractedFiltersProtocol(
                filters=FiltersModel(price_from=180.0, price_to=160.0)
            )

    async def test_search_without_slots(
        self,
        db_protocol_rollback,
        account_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        search_clause_protocol = SearchClauseProtocol(
            latitude=52.3675734,
            longitude=4.9041389,
            distance=settings.SEARCH_DISTANCE,  # Amsterdam
        )
        store.input(search_clause_protocol)
        assert not store.is_active()

        filter_clause_protocol = FilterClauseProtocol(
            join_clause=None,
            where_clause=None,
            is_specified=False,
        )
        store.input(filter_clause_protocol)
        assert not store.is_active()

        extracted_filters_protocol = ExtractedFiltersProtocol(
            filters=FiltersModel()
        )
        store.input(extracted_filters_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, FoundLocationsProtocol)
        assert result.hits

        assert all(
            space.get('is_available') is False
            for record in result.hits
            for space in record.get('spaces', [])
        )

    async def test_search_no_account_favorite_null(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        search_clause_protocol = SearchClauseProtocol(
            latitude=52.3675734,
            longitude=4.9041389,
            distance=settings.SEARCH_DISTANCE,  # Amsterdam
        )
        store.input(search_clause_protocol)
        assert not store.is_active()

        filter_clause_protocol = FilterClauseProtocol(
            join_clause=None,
            where_clause=None,
            is_specified=False,
        )
        store.input(filter_clause_protocol)
        assert not store.is_active()

        extracted_filters_protocol = ExtractedFiltersProtocol(
            filters=FiltersModel()
        )
        store.input(extracted_filters_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, FoundLocationsProtocol)
        assert result.hits

        assert all(
            space.get('favorite') is None
            for record in result.hits
            for space in record.get('spaces', [])
        )

    async def test_search_with_empty_arrays_in_filters(
        self,
        db_protocol_rollback,
        _with_empty_arrays_in_filters_clause_protocol,
        account_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        _venue,
    ):
        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        search_clause_protocol = SearchClauseProtocol(
            latitude=52.3675734,
            longitude=4.9041389,
            distance=settings.SEARCH_DISTANCE,  # Amsterdam
        )
        store.input(search_clause_protocol)
        assert not store.is_active()

        store.input(_with_empty_arrays_in_filters_clause_protocol)
        assert not store.is_active()

        extracted_filters_protocol = ExtractedFiltersProtocol(
            filters=FiltersModel()
        )
        store.input(extracted_filters_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, FoundLocationsProtocol)
        assert result.hits

    async def test_search_with_collection_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        store = FoundLocations(request=mocked_aiohttp_request)

        collection = await conn.fetchrow(
            """
            select  c.slug
            from    collection c
            join    rel_organisation_collection roc on c.collection_id = roc.collection_id
            join    organisation o on roc.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   v.is_active is true
            and     s.is_active is true
            order by random()
            limit   1;
            """
        )
        assert collection
        collection_slug = collection['slug']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        search_clause_protocol = SearchClauseProtocol(
            longitude=None,
            latitude=None,
            distance=settings.SEARCH_DISTANCE,
        )
        store.input(search_clause_protocol)
        assert not store.is_active()

        filter_clause_protocol = FilterClauseProtocol(
            join_clause=None,
            where_clause=(V('s.space_collection_slug') == collection_slug),
            is_specified=True,
        )
        store.input(filter_clause_protocol)
        assert not store.is_active()

        extracted_filters_protocol = ExtractedFiltersProtocol(
            filters=FiltersModel(
                collection_slug=collection_slug,
                has_distance_disabled=True,
            )
        )
        store.input(extracted_filters_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, FoundLocationsProtocol)
        assert result.hits


@pytest.mark.asyncio
class TestWithSearchInputClause:
    @staticmethod
    def _get_extracted_filters_protocol(test_case):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                search='Amster'
                if test_case == 'search_query_provided'
                else None,
            )
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'search_query_provided',
            'search_query_not_provided',
        ],
    )
    async def test_with_search_input_clause(self, test_case):
        filter_ = WithSearchInputClause()

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            test_case
        )
        filter_.input(extracted_filters_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, FilterClauseProtocol)
        assert bool(result.is_specified) == (
            test_case == 'search_query_provided'
        )
        assert not result.join_clause
        assert bool(result.where_clause) == (
            test_case == 'search_query_provided'
        )


@pytest.mark.asyncio
class TestWithSearchClause:
    @staticmethod
    def _get_extracted_search_location_protocol(test_case):
        return ExtractedSearchLocationProtocol(
            location_filter=SearchLocationModel(
                latitude=10.0000
                if test_case != 'empty_coordinates_provided'
                else None,
                longitude=10.0000
                if test_case != 'empty_coordinates_provided'
                else None,
            )
            if test_case == 'location_filter_provided'
            else None
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'location_filter_provided',
            'location_filter_not_provided',
            'empty_coordinates_provided',
        ],
    )
    async def test_with_search_clause(self, test_case):
        filter_ = WithSearchClause()

        extracted_search_location_protocol = (
            self._get_extracted_search_location_protocol(test_case)
        )
        filter_.input(extracted_search_location_protocol)
        assert filter_.is_active()

        result = await filter_.output()
        assert isinstance(result, SearchClauseProtocol)
        assert bool(result.longitude) == (
            test_case == 'location_filter_provided'
        )
        assert result.distance
        assert bool(result.latitude) == (
            test_case == 'location_filter_provided'
        )
