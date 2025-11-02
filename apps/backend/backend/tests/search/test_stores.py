"""
backend.tests.search.test_stores
"""

import enum
import random
from datetime import datetime, timedelta

import pytest
from buildpg import V, render
from thefuzz import fuzz

from backend.apps.search.filters.with_search_input_clause import (
    WithSearchInputClause,
)
from backend.apps.search.filters.with_social_venue_clause import (
    WithSocialVenueClause,
)
from backend.apps.space.types import SpaceBookingTypes
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.apps.search.filters.with_collection_clause import (
    WithCollectionClause,
)
from backend.apps.search.filters.with_direct_booking_clause import (
    WithDirectBookingClause,
)
from backend.apps.search.filters.with_favorites_clause import (
    WithFavoritesClause,
)
from backend.apps.search.filters.with_seats_clause import WithSeatsClause
from backend.apps.search.filters.with_post_payment_clause import (
    WithPostPaymentClause,
)
from backend.apps.search.filters.with_prices_clause import WithPricesClause
from backend.apps.search.search.protocols import SearchClauseProtocol
from backend.apps.search.stores.found_locations import FoundLocations
from backend.apps.search.validators.models import FiltersModel
from backend.apps.venue.types import VenueType
from backend.main import settings
from backend.tests.calendar_client_mock import (
    DUMMY_CALENDAR_PROFILE_ID,
    DUMMY_CALENDAR_ACCESS_TOKEN,
    DUMMY_CALENDAR_REFRESH_TOKEN,
    DUMMY_CALENDAR_ID,
)
from backend.tests.conftest import truncate_table, round_value


class FoundLocationsWithFavoritesFilterTestCases(enum.Enum):
    SINGLE_FILTER = enum.auto()
    MULTIPLE_FILTERS = enum.auto()
    MULTIPLE_FAVORITES = enum.auto()


@pytest.mark.asyncio
class TestFoundLocationsWithFavoritesFilter:
    @staticmethod
    def _get_with_search_clause_protocol(longitude, latitude):
        return SearchClauseProtocol(
            longitude=longitude, latitude=latitude, distance=10000
        )

    @staticmethod
    async def _get_with_filters_clause_protocol(
        extracted_filters_protocol, request
    ):
        filter_ = WithFavoritesClause(request=request)
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    def _get_extracted_filters_protocol(test_case):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                has_favorites_only=True,
                is_direct_booking=None
                if test_case
                == FoundLocationsWithFavoritesFilterTestCases.SINGLE_FILTER
                else True,
            )
        )

    @pytest.mark.parametrize(
        'test_case,expected_spaces',
        [
            (FoundLocationsWithFavoritesFilterTestCases.SINGLE_FILTER, 1),
            (FoundLocationsWithFavoritesFilterTestCases.MULTIPLE_FILTERS, 1),
            (
                FoundLocationsWithFavoritesFilterTestCases.MULTIPLE_FAVORITES,
                2,
            ),
        ],
    )
    async def test_search_favorites_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
        expected_spaces,
    ):
        conn = db_protocol_rollback.connection
        request = mocked_aiohttp_request
        request['account'] = account_protocol.account
        account_id = account_protocol.account.account_id

        store = FoundLocations(request=request)

        store.input(db_protocol_rollback)

        # truncate rel_account_favorite_space table
        await truncate_table(conn, 'rel_account_favorite_space')

        # add spaces to the user's favorites
        where_clause = V('true')
        limit = V(str(expected_spaces))

        # get venue ID with at least 2 active spaces
        venue_id_with_at_least_two_spaces = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    geo g on v.geo_id = g.geo_id
            join    "space" s on v.venue_id = s.venue_id
            where   g.city = 'Amsterdam' and s.is_active = true
            group by v.venue_id
            having  count(s.space_id) > 2;
            """
        )
        assert venue_id_with_at_least_two_spaces

        # get venue geo data
        venue_geo = await conn.fetchrow(
            """
            select  g.latitude
            ,       g.longitude
            from    geo g
            join    venue v on g.geo_id = v.geo_id
            where   v.venue_id = $1;
            """,
            venue_id_with_at_least_two_spaces,
        )
        assert venue_geo
        latitude = venue_geo['latitude']
        longitude = venue_geo['longitude']
        assert latitude, longitude

        if (
            test_case
            == FoundLocationsWithFavoritesFilterTestCases.MULTIPLE_FILTERS
        ):
            where_clause = (
                V('s.space_booking_type') == SpaceBookingTypes.DIRECT.value
            )
            # set all venue space type to direct
            await conn.execute(
                """
                update  "space" s
                set     space_booking_type = 'DIRECT'::spacebookingtypes
                where   s.venue_id = $1;
                """,
                venue_id_with_at_least_two_spaces,
            )

        query_template = """
            insert into rel_account_favorite_space(account_id, space_id)
            select  :account_id
            ,       s.space_id
            from    "space" s
            where   :where_clause
            and     s.venue_id = :venue_id
            limit   :limit
            returning space_id;
            """
        query, args = render(
            query_template,
            account_id=account_id,
            where_clause=where_clause,
            limit=limit,
            venue_id=venue_id_with_at_least_two_spaces,
        )

        favorites = await conn.fetch(query, *args)

        favorite_space_ids = [space['space_id'] for space in favorites]
        assert favorite_space_ids

        with_search_clause_protocol = self._get_with_search_clause_protocol(
            latitude=latitude, longitude=longitude
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            test_case
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol, request
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()

        found_venues = result.hits
        assert len(found_venues) == 1

        found_spaces = found_venues[0]['spaces']
        assert len(found_spaces) <= expected_spaces

        # check the found space IDs equals the favorite space IDs
        found_space_ids = [space['space_id'] for space in found_spaces]
        assert sorted(found_space_ids) == sorted(favorite_space_ids)


class FoundLocationsWithPricesFilterTestCases(enum.Enum):
    FULL_PRICE_RANGE_ALL_SPACES = enum.auto()
    ZERO_STARTED_FILTER_PRICE = enum.auto()
    LEFT_BOUNDARY_OUT_OF_FILTER_RANGE = enum.auto()
    RIGHT_BOUNDARY_OUT_OF_FILTER_RANGE = enum.auto()
    ALL_OUT_OF_RANGE = enum.auto()


@pytest.mark.asyncio
class TestFoundLocationsWithPricesFilter:
    @staticmethod
    def _get_with_search_clause_protocol(longitude, latitude):
        return SearchClauseProtocol(
            longitude=longitude, latitude=latitude, distance=10000
        )

    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithPricesClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    def _get_extracted_filters_protocol(price_from, price_to):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                price_from=price_from,
                price_to=price_to,
            )
        )

    @pytest.mark.parametrize(
        'test_case,expected_spaces',
        [
            (
                FoundLocationsWithPricesFilterTestCases.FULL_PRICE_RANGE_ALL_SPACES,
                2,
            ),
            (
                FoundLocationsWithPricesFilterTestCases.ZERO_STARTED_FILTER_PRICE,
                2,
            ),
            (
                FoundLocationsWithPricesFilterTestCases.LEFT_BOUNDARY_OUT_OF_FILTER_RANGE,
                1,
            ),
            (
                FoundLocationsWithPricesFilterTestCases.RIGHT_BOUNDARY_OUT_OF_FILTER_RANGE,
                1,
            ),
            (
                FoundLocationsWithPricesFilterTestCases.ALL_OUT_OF_RANGE,
                0,
            ),
        ],
    )
    async def test_search_prices_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
        expected_spaces,
    ):
        conn = db_protocol_rollback.connection

        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        # truncate space table and leave only two spaces from Amsterdam
        spaces = await conn.fetch(
            """
            with selected_spaces as (
                select  s.space_id, s.half_day_price, o.service_fee, o.vat_rate
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    geo g on v.geo_id = g.geo_id
                where   s.is_active = true
                and     g.city = 'Amsterdam'
                order by random()
                limit   2
            ),
            _deleted_spaces as (
                delete from "space" s
                where   s.space_id not in (select space_id from selected_spaces)
            )
            select space_id, half_day_price, service_fee, vat_rate from selected_spaces;
            """
        )
        assert len(spaces) == 2
        space_prices_with_fee = [
            round_value(
                space['half_day_price'] * (100 + space['vat_rate']) / 100
                + space['half_day_price'] * space['service_fee'] / 100 * 1.21,
                2,
            )
            for space in spaces
        ]

        with_search_clause_protocol = self._get_with_search_clause_protocol(
            latitude=52.3675734, longitude=4.9041389  # Amsterdam
        )
        store.input(with_search_clause_protocol)

        price_from = 3000
        price_to = 4000
        if (
            test_case
            == FoundLocationsWithPricesFilterTestCases.FULL_PRICE_RANGE_ALL_SPACES
        ):
            price_from = min(space_prices_with_fee) - 10
            price_to = max(space_prices_with_fee) + 10
        elif (
            test_case
            == FoundLocationsWithPricesFilterTestCases.ZERO_STARTED_FILTER_PRICE
        ):
            price_from = 0
            price_to = max(space_prices_with_fee) + 10
        elif (
            test_case
            == FoundLocationsWithPricesFilterTestCases.LEFT_BOUNDARY_OUT_OF_FILTER_RANGE
        ):
            price_from = min(space_prices_with_fee) + 10
            price_to = max(space_prices_with_fee) + 10
        elif (
            test_case
            == FoundLocationsWithPricesFilterTestCases.RIGHT_BOUNDARY_OUT_OF_FILTER_RANGE
        ):
            price_from = min(space_prices_with_fee) - 10
            price_to = max(space_prices_with_fee) - 10

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            price_from, price_to
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits

        found_spaces = []
        for hit in hits:
            assert hit.get('organisation_rating') is not None
            assert hit.get('images')
            if _spaces := hit.get('spaces'):
                found_spaces.extend(_spaces)

        assert bool(hits) == bool(expected_spaces)
        assert bool(found_spaces) == bool(expected_spaces)

        found_spaces_ids = {space['space_id'] for space in found_spaces}
        assert bool(found_spaces_ids) == bool(expected_spaces)

        # check the found spaces number is correct
        assert len(found_spaces_ids) == expected_spaces

        # https://asq.atlassian.net/browse/WM-2399
        # Test that space price in the search results includes the service fee
        for space in found_spaces:
            space_id = space['space_id']
            result_price = space['half_day_price']
            raw_price = await conn.fetchval(
                """
                select  round(
                            (
                                s.half_day_price * (100 + o.vat_rate::int4) / 100
                                +
                                (s.half_day_price * o.service_fee::int4 / 100) * 1.21
                            )::numeric
                            , 2
                        )
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                where   s.space_id = $1;
                """,
                space_id,
            )
            assert raw_price
            assert round_value(raw_price, 2) == round_value(result_price, 2)


@pytest.mark.asyncio
class TestFoundLocationsWithSeatsFilter:
    @staticmethod
    def _get_with_search_clause_protocol(longitude, latitude):
        return SearchClauseProtocol(
            longitude=longitude, latitude=latitude, distance=10000
        )

    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithSeatsClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    def _get_extracted_filters_protocol(seats_choice):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(attendees=seats_choice)
        )

    @pytest.mark.parametrize(
        'seats_choice,expected_spaces',
        [
            # standard cases
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
            (5, 2),
            (6, 2),
            (7, 2),
            (8, 2),
            (9, 2),
            (10, 2),
            (20, 2),
            (30, 2),
            (40, 2),
            (50, 2),
            (60, 2),
            # one space fits the filter the other does not
            (10, 1),
        ],
    )
    async def test_search_seats_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        seats_choice,
        expected_spaces,
    ):
        conn = db_protocol_rollback.connection

        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        # truncate space table and leave only two spaces from Amsterdam
        spaces = await conn.fetch(
            """
            with selected_spaces as (
                select  s.space_id
                from    "space" s
                join    space_configuration sc on s.space_id = sc.space_id
                join    venue v on s.venue_id = v.venue_id
                join    geo g on v.geo_id = g.geo_id
                where   s.is_active = true
                and     g.city = 'Amsterdam'
                and     sc.is_default = true
                order by random()
                limit   2
            ),
            _deleted_spaces as (
                delete from "space" s
                where   s.space_id not in (select space_id from selected_spaces)
            )
            select space_id from selected_spaces;
            """
        )
        assert spaces
        space_ids = [space['space_id'] for space in spaces]

        assert (
            await conn.fetchval(
                """
            select count(1) from "space";
            """
            )
            == 2
        )

        # adjust spaces configuration capacity
        capacity_range = 3 if seats_choice and seats_choice < 10 else 10
        await conn.execute(
            """
            update  space_configuration sc
            set     min_guests = $1::int
            ,       max_guests = $1::int + $2::int
            where   sc.space_id = any($3::int[]);
            """,
            seats_choice,
            capacity_range,
            space_ids,
        )

        # for test case when only one space is expected from the response
        if expected_spaces == 1:
            space_id_to_remove = random.choice(space_ids)
            await conn.execute(
                """
                update  space_configuration sc
                set     min_guests = 1
                ,       max_guests = 2
                where   sc.space_id = $1;
                """,
                space_id_to_remove,
            )
            space_ids.remove(space_id_to_remove)

        with_search_clause_protocol = self._get_with_search_clause_protocol(
            latitude=52.3675734, longitude=4.9041389  # Amsterdam
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            seats_choice
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits
        found_spaces = []

        for hit in hits:
            assert hit['venue_type']
            if _spaces := hit.get('spaces'):
                found_spaces.extend(_spaces)

        assert found_spaces

        found_spaces_ids = {space['space_id'] for space in found_spaces}
        assert found_spaces_ids

        # check the found spaces number is correct
        assert len(found_spaces_ids) == expected_spaces

        # check the found space IDs are correct
        assert sorted(found_spaces_ids) == sorted(space_ids)


@pytest.mark.asyncio
class TestFoundLocationsWithPostPaymentFilter:
    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithPostPaymentClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    def _get_extracted_filters_protocol(is_filter_applied):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(is_post_payment=is_filter_applied)
        )

    @pytest.mark.parametrize(
        'is_filter_applied',
        [False, True],
    )
    async def test_post_payment_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        is_filter_applied,
    ):
        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=None, latitude=None, distance=None
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            is_filter_applied
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits
        found_spaces = []

        for hit in hits:
            if _spaces := hit.get('spaces'):
                found_spaces.extend(_spaces)

        assert found_spaces

        if is_filter_applied:
            assert all(space['is_afterpay_allowed'] for space in found_spaces)
        else:
            assert any(
                space['is_afterpay_allowed'] is False for space in found_spaces
            )


@pytest.mark.asyncio
class TestFoundLocationsWithVenueTypeFilter:
    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithSocialVenueClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    def _get_extracted_filters_protocol(is_filter_applied):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(is_social=is_filter_applied)
        )

    @pytest.mark.parametrize(
        'is_filter_applied',
        [False, True],
    )
    async def test_venue_type_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        is_filter_applied,
        account_protocol,  # conftest fixture
    ):
        account = account_protocol.account
        account_id = account.account_id
        conn = db_protocol_rollback.connection
        request = mocked_aiohttp_request
        request['account'] = account

        store = FoundLocations(request=request)

        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=None, latitude=None, distance=None
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            is_filter_applied
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        # mark any space as favorite
        await conn.execute(
            """
            insert into rel_account_favorite_space(account_id, space_id)
            select  $1
            ,       s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            where   s.is_active = true
            and     v.venue_type = $2::venuetype
            limit   1;
            """,
            account_id,
            VenueType.SOCIAL.value
            if is_filter_applied
            else VenueType.BUSINESS.value,
        )

        result = await store.output()
        hits = result.hits
        found_spaces = []

        for hit in hits:
            if is_filter_applied:
                assert hit['venue_type'] == VenueType.SOCIAL.value
            if _spaces := hit.get('spaces'):
                found_spaces.extend(_spaces)

        assert found_spaces
        assert any(space['is_favorite'] for space in found_spaces)


@pytest.mark.asyncio
class TestFoundLocationsWithVenueTagFilter:
    @staticmethod
    def _get_extracted_filters_protocol(is_filter_applied, tag):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(tag=tag if is_filter_applied else None)
        )

    @pytest.mark.parametrize(
        'is_filter_applied',
        [False, True],
    )
    async def test_venue_tag_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        is_filter_applied,
    ):
        conn = db_protocol_rollback.connection

        tag = await conn.fetchval(
            """
            select  tt.nl
            from    tag_translation tt
            join    tag t on t.tag_id = tt.tag_id
            join    venue_tag vt on t.tag_id = vt.tag_id
            join    venue v on v.venue_id = vt.venue_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.is_active = true
            limit   1;
            """
        )
        assert tag

        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=None, latitude=None, distance=None
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            is_filter_applied, tag
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = FilterClauseProtocol(
            join_clause=None,
            where_clause=None,
            is_specified=False,
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits
        assert hits

        if is_filter_applied:
            for venue in hits:
                venue_id = venue['venue_id']
                venue_tags = await conn.fetch(
                    """
                    select  tt.nl
                    from    tag_translation tt
                    join    tag t on t.tag_id = tt.tag_id
                    join    venue_tag vt on t.tag_id = vt.tag_id
                    where   vt.venue_id = $1;
                    """,
                    venue_id,
                )
                assert tag in [tag['nl'] for tag in venue_tags]


@pytest.mark.asyncio
class TestFoundLocationsWithDirectBookingFilter:
    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithDirectBookingClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    def _get_extracted_filters_protocol(is_filter_applied):
        return ExtractedFiltersProtocol(
            filters=FiltersModel(is_direct_booking=is_filter_applied)
        )

    @pytest.mark.parametrize(
        'is_filter_applied',
        [False, True],
    )
    async def test_direct_booking_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        is_filter_applied,
    ):
        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=None, latitude=None, distance=None
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            is_filter_applied
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits
        found_spaces = []

        for hit in hits:
            if _spaces := hit.get('spaces'):
                found_spaces.extend(_spaces)

        assert found_spaces

        if is_filter_applied:
            assert all(
                space['booking_type'] == SpaceBookingTypes.DIRECT.value
                for space in found_spaces
            )
        else:
            assert any(
                space['booking_type'] == SpaceBookingTypes.MANUAL.value
                for space in found_spaces
            )


class AvailabilityOverruleTestCase(enum.Enum):
    NO_TIME_FILTER_APPLIED = enum.auto()
    SLOTS_WITHIN_BUSINESS_HOURS = enum.auto()
    SLOTS_BEYOND_BUSINESS_HOURS_LEFT_BOUNDARY = enum.auto()
    SLOTS_BEYOND_BUSINESS_HOURS_RIGHT_BOUNDARY = enum.auto()
    SLOTS_BEYOND_BUSINESS_HOURS_ALL = enum.auto()
    SLOTS_CLOSE_TO_BUSINESS_HOURS_LEFT_BOUNDARY = enum.auto()
    SLOTS_CLOSE_TO_BUSINESS_HOURS_RIGHT_BOUNDARY = enum.auto()
    SLOTS_WITHIN_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED = enum.auto()
    SLOTS_WITHIN_BUSINESS_HOURS_HAS_AVAILABILITY_CLOSED = enum.auto()
    SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_CLOSED = enum.auto()
    SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED = enum.auto()


@pytest.mark.asyncio
class TestFoundLocationsAvailabilityOverrule:
    """
    Test to check the space availability overrules the venue business hours.
    """

    @staticmethod
    def _get_with_filters_clause_protocol():
        return FilterClauseProtocol(
            join_clause=None,
            where_clause=None,
            is_specified=False,
        )

    @staticmethod
    def _get_extracted_filters_protocol(test_case):
        monday = datetime.now(tz=None)
        # get next Monday
        while monday.isoweekday() != 1:
            monday += timedelta(days=1)

        slot_from = monday.replace(hour=10, minute=0)  # 10-00
        slot_to = slot_from + timedelta(hours=2)  # 12-00

        if (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_LEFT_BOUNDARY
        ):
            slot_from = monday.replace(hour=8, minute=0)  # 8-00 12-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_CLOSE_TO_BUSINESS_HOURS_LEFT_BOUNDARY
        ):
            slot_from = monday.replace(hour=9, minute=0)  # 9-00 12-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_CLOSE_TO_BUSINESS_HOURS_RIGHT_BOUNDARY
        ):
            slot_to = slot_from + timedelta(hours=9)  # 10-00 19-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_RIGHT_BOUNDARY
        ):
            slot_to = slot_from + timedelta(hours=10)  # 10-00 20-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_ALL
        ):
            slot_from = monday.replace(hour=19, minute=30)  # 19-30
            slot_to = slot_from + timedelta(hours=1, minutes=30)  # 21-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED
        ):
            slot_from = monday.replace(hour=20, minute=00)  # 20-00
            slot_to = slot_from + timedelta(hours=2)  # 22-00

        return ExtractedFiltersProtocol(
            filters=FiltersModel(
                price_from=None,
                price_to=None,
                slot_from=None
                if test_case
                == AvailabilityOverruleTestCase.NO_TIME_FILTER_APPLIED
                else f'{slot_from:%Y-%m-%d %H:%M}',
                slot_to=None
                if test_case
                == AvailabilityOverruleTestCase.NO_TIME_FILTER_APPLIED
                else f'{slot_to:%Y-%m-%d %H:%M}',
                categories=None,
                facilities=None,
                features=None,
                is_direct_booking=None,
                attendees=None,
                configurations=None,
                has_favorites_only=None,
            )
        )

    @staticmethod
    async def setup_venues(conn):
        # clean all the venues from test DB
        await conn.execute(
            """
            delete from venue;
            """
        )

        # insert one venue in Amsterdam
        venue = await conn.fetchrow(
            """
            insert into venue(venue_name, geo_id, organisation_id, contact_name, contact_email, is_active)
            values (
                'Test venue',
                (select geo_id from geo where city = 'Amsterdam' order by random() limit 1),
                (
                    select  o.organisation_id
                    from    organisation o
                    join    account_organisation_role aor on aor.organisation_id = o.organisation_id
                    join    account a on aor.account_id = a.account_id
                    order by random()
                    limit 1
                ),
                'Test contact',
                'person_1@asq.global',
                true
            )
            returning *;
            """
        )
        assert venue

        # insert venue working time
        await conn.execute(
            """
            insert into working_time(venue_id, week_day, open_time, close_time)
            values ($1, 1, 540, 1200);  -- 9:00 - 20:00 Monday
            """,
            venue['venue_id'],
        )

        # insert one space
        space = await conn.fetchrow(
            """
            insert into "space"(venue_id, internal_name, booking_limit, is_active)
            values ($1, 'Space', 0, true)
            returning *;
            """,
            venue['venue_id'],
        )
        assert space

        return venue, space

    @staticmethod
    async def setup_availability(
        conn, space_id, test_case, slot_from, slot_to
    ):
        # insert availability record for the space
        is_opened = None

        if (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_WITHIN_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED
        ):
            is_opened = True
            slot_from = slot_from + timedelta(hours=1)  # 11-00
            slot_to = slot_to + timedelta(hours=2)  # 14-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_WITHIN_BUSINESS_HOURS_HAS_AVAILABILITY_CLOSED
        ):
            is_opened = False
            slot_from = slot_from + timedelta(hours=1)  # 11-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_CLOSED
        ):
            is_opened = False
            slot_from = slot_from + timedelta(hours=10)  # 20-00
            slot_to = slot_from + timedelta(hours=2)  # 22-00
        elif (
            test_case
            == AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED
        ):
            is_opened = True
            slot_from = slot_from + timedelta(hours=10)  # 20-00
            slot_to = slot_from + timedelta(hours=2)  # 22-00

        if is_opened is not None:
            await conn.execute(
                """
                insert into space_availability(space_id, slot_from, slot_to, is_opened)
                select $1, $2, $3, $4;
                """,
                space_id,
                slot_from,
                slot_to,
                is_opened,
            )

    @pytest.mark.parametrize(
        'test_case,has_results',
        [
            (AvailabilityOverruleTestCase.NO_TIME_FILTER_APPLIED, True),
            (AvailabilityOverruleTestCase.SLOTS_WITHIN_BUSINESS_HOURS, True),
            (
                AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_LEFT_BOUNDARY,
                False,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_RIGHT_BOUNDARY,
                False,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_ALL,
                False,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_CLOSE_TO_BUSINESS_HOURS_LEFT_BOUNDARY,
                True,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_CLOSE_TO_BUSINESS_HOURS_RIGHT_BOUNDARY,
                True,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_WITHIN_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED,
                True,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_WITHIN_BUSINESS_HOURS_HAS_AVAILABILITY_CLOSED,
                False,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_CLOSED,
                False,
            ),
            (
                AvailabilityOverruleTestCase.SLOTS_BEYOND_BUSINESS_HOURS_HAS_AVAILABILITY_OPENED,
                True,
            ),
        ],
    )
    async def test_search_by_location_availability_overrule(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
        has_results,
    ):
        conn = db_protocol_rollback.connection

        venue, space = await self.setup_venues(conn)

        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=4.9041389,
            latitude=52.3675734,
            distance=settings.SEARCH_DISTANCE,
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = self._get_extracted_filters_protocol(
            test_case
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = self._get_with_filters_clause_protocol()
        store.input(with_filters_clause_protocol)

        slot_from = extracted_filters_protocol.filters.slot_from
        slot_to = extracted_filters_protocol.filters.slot_to
        await self.setup_availability(
            conn, space['space_id'], test_case, slot_from, slot_to
        )

        result = await store.output()
        found_venues = result.hits
        assert found_venues

        # check the venue and its spaces are in search results
        assert found_venues[0]['venue_id'] == venue['venue_id']
        assert found_venues[0]['spaces']
        assert found_venues[0]['spaces'][0]['space_id'] == space['space_id']


@pytest.mark.asyncio
class TestFoundLocationsWithDistanceFilter:
    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithCollectionClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @pytest.mark.parametrize(
        'has_distance_disabled,expected_search_results',
        [
            (True, 2),
            (False, 1),
        ],
    )
    async def test_search_distance_filter(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        has_distance_disabled,
        expected_search_results,
    ):
        conn = db_protocol_rollback.connection

        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        # truncate space table and leave only two active spaces of the same organisation but from different cities
        amsterdam_space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    geo g on v.geo_id = g.geo_id
            where   s.is_active = true
            and     g.city = 'Amsterdam'
            order by random()
            limit   1
            """
        )
        assert amsterdam_space_id
        utrecht_space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    geo g on v.geo_id = g.geo_id
            where   s.is_active = true
            and     g.city = 'Utrecht'
            order by random()
            limit   1
            """
        )
        assert utrecht_space_id

        # get random active venue
        venue = await conn.fetchrow(
            """
            select  v.venue_id
            ,       c.collection_id
            ,       c.slug
            ,       g.longitude as venue_longitude
            ,       g.latitude as venue_latitude
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
            join    collection c on roc.collection_id = c.collection_id
            join    geo g on g.geo_id = v.geo_id
            where   v.is_active is true
            order by random()
            limit   1;
            """
        )
        assert venue

        # link two spaces to the venue
        await conn.execute(
            """
            update  "space" s
            set     venue_id = $1
            where   s.space_id in ($2, $3);
            """,
            venue['venue_id'],
            amsterdam_space_id,
            utrecht_space_id,
        )

        # delete other spaces
        await conn.execute(
            """
            delete from "space" where space_id not in ($1, $2);
            """,
            amsterdam_space_id,
            utrecht_space_id,
        )

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=None
            if has_distance_disabled
            else venue['venue_longitude'],
            latitude=None
            if has_distance_disabled
            else venue['venue_latitude'],
            distance=10000,
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = ExtractedFiltersProtocol(
            filters=FiltersModel(
                collection_slug=venue['slug'],
                has_distance_disabled=has_distance_disabled,
            )
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits

        found_spaces = []
        for hit in hits:
            if _spaces := hit.get('spaces'):
                found_spaces.extend(_spaces)

        assert bool(hits) == bool(expected_search_results)
        assert bool(found_spaces) == bool(expected_search_results)

        for space in found_spaces:
            assert space.get('attendees', {}).get(
                'min_guests'
            ) == await conn.fetchval(
                """
                select  min(sc.min_guests)
                from    space_configuration sc
                where   sc.space_id = $1;
                """,
                space.get('space_id'),
            )
            assert space.get('attendees', {}).get(
                'max_guests'
            ) == await conn.fetchval(
                """
                select  max(sc.max_guests)
                from    space_configuration sc
                where   sc.space_id = $1;
                """,
                space.get('space_id'),
            )
            assert space.get('is_new')


@pytest.mark.asyncio
@pytest.mark.skip
class TestFoundLocationsWithSynchronizedCalendar:
    """
    Search results ordering by the synchronized spaces first is disabled.
    Enable this test when the feature is enabled again.
    """

    @staticmethod
    async def _use_search(db_protocol_rollback, request):
        store = FoundLocations(request=request)
        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            # Nieuwe Keizersgracht 1A, Amsterdam, 1018DR
            longitude=4.904195200000001,
            latitude=52.36525460000001,
            distance=settings.SEARCH_DISTANCE,
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = ExtractedFiltersProtocol(
            filters=FiltersModel()
        )
        store.input(extracted_filters_protocol)

        with_filters_clause_protocol = FilterClauseProtocol(
            join_clause=None,
            where_clause=None,
            is_specified=False,
        )
        store.input(with_filters_clause_protocol)

        return await store.output()

    async def test_search_with_synchronized_calendar(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # use search in Amsterdam
        result = await self._use_search(
            db_protocol_rollback, mocked_aiohttp_request
        )

        found_venues = result.hits
        assert found_venues

        # get the last found space
        last_found_space = found_venues[-1]['spaces'][-1]
        assert last_found_space
        space_id = last_found_space['space_id']

        # add synchronized calendar to the last found space
        calendar_access = await conn.fetchrow(
            """
            insert into space_calendar_access(
                account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                provider_service
            )
            select  a.account_id
            ,       $1
            ,       $2
            ,       $3
            ,       $4
            ,       now() + interval '1 hour'
            ,       'google'
            ,       'google'
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            join    "role" r on aor.role_id = r.role_id
            where   s.space_id = $1
            and     r.role_type = 'OWNER'::roletype
            returning *;
            """,
            space_id,
            DUMMY_CALENDAR_PROFILE_ID,
            DUMMY_CALENDAR_ACCESS_TOKEN,
            DUMMY_CALENDAR_REFRESH_TOKEN,
        )
        assert calendar_access

        calendar = await conn.fetchrow(
            """
            insert into space_calendar(
                space_id, calendar_id, space_calendar_access_id, calendar_name, is_deleted, is_synchronized, is_new
            )
            select  $1
            ,       $2
            ,       $3
            ,       'Test calendar'
            ,       false
            ,       true
            ,       true
            returning *;
            """,
            space_id,
            DUMMY_CALENDAR_ID,
            calendar_access['space_calendar_access_id'],
        )
        assert calendar

        # once calendar is synchronized, check the space is at the search results top
        result = await self._use_search(db_protocol_rollback)

        found_venues = result.hits
        assert found_venues

        first_found_space_after_sync = found_venues[0]['spaces'][0]
        assert first_found_space_after_sync
        assert first_found_space_after_sync == last_found_space

        # unsync the space calendar
        await conn.execute(
            """
            update  space_calendar sc
            set     is_synchronized = false
            where   sc.space_id = $1;
            """,
            space_id,
        )

        # check space is not at the top again
        result = await self._use_search(db_protocol_rollback)

        found_venues = result.hits
        assert found_venues

        first_found_space_after_unsync = found_venues[0]['spaces'][0]
        last_found_space_after_unsync = found_venues[-1]['spaces'][-1]
        assert first_found_space_after_unsync
        assert first_found_space_after_sync != first_found_space_after_unsync
        assert last_found_space_after_unsync == last_found_space


@pytest.mark.asyncio
class TestFoundLocationsWithSearchQueryFilter:
    @staticmethod
    async def _get_with_filters_clause_protocol(extracted_filters_protocol):
        filter_ = WithSearchInputClause()
        filter_.input(extracted_filters_protocol)
        return await filter_.output()

    @staticmethod
    async def _get_extracted_filters_protocol(conn, test_case):
        search_query = None

        if test_case in (
            'search_query_matches_city_name',
            'search_query_partially_in_city_name',
            'search_query_is_similar_to_city_name',
        ):
            search_query = (
                'Amsterdam'
                if test_case == 'search_query_matches_city_name'
                else 'Amst'
            )
            if test_case == 'search_query_is_similar_to_city_name':
                search_query = 'Amst3rdam'
        elif test_case in (
            'search_query_matches_region_name',
            'search_query_partially_in_region_name',
            'search_query_is_similar_to_region_name',
        ):
            search_query = (
                'Gelderland'
                if test_case == 'search_query_matches_region_name'
                else 'gelderl'
            )
            if test_case == 'search_query_is_similar_to_region_name':
                search_query = 'gelerland'
        elif test_case in (
            'search_query_matches_location_name',
            'search_query_partially_matches_location_name',
            'search_query_is_similar_to_location_name',
        ):
            search_query = await conn.fetchval(
                """
                select  v.venue_name
                from    venue v
                join    space s on v.venue_id = s.venue_id
                where   s.is_active = true
                limit   1;
                """
            )
            assert search_query
            if test_case == 'search_query_partially_matches_location_name':
                search_query = search_query[:3]
            elif test_case == 'search_query_is_similar_to_location_name':
                search_query = search_query[:-1] + '3'
        elif test_case in (
            'search_query_matches_space_name',
            'search_query_partially_matches_space_name',
            'search_query_is_similar_to_space_name',
        ):
            search_query = await conn.fetchval(
                """
                select  s.internal_name
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                where   s.is_active = true
                limit   1;
                """
            )
            assert search_query
            if test_case == 'search_query_partially_matches_space_name':
                search_query = search_query[:3]
            elif test_case == 'search_query_is_similar_to_space_name':
                search_query = search_query[:-1] + '$'

        return ExtractedFiltersProtocol(
            filters=FiltersModel(search=search_query)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            ('search_query_matches_city_name'),
            ('search_query_partially_in_city_name'),
            ('search_query_is_similar_to_city_name'),
            ('search_query_matches_region_name'),
            ('search_query_partially_in_region_name'),
            ('search_query_is_similar_to_region_name'),
            ('search_query_matches_location_name'),
            ('search_query_partially_matches_location_name'),
            ('search_query_is_similar_to_location_name'),
            ('search_query_matches_space_name'),
            ('search_query_partially_matches_space_name'),
            ('search_query_is_similar_to_space_name'),
            ('no_search_query'),
        ],
    )
    async def test_found_locations_with_search_query_filter(  # noqa: C901
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = FoundLocations(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)

        with_search_clause_protocol = SearchClauseProtocol(
            longitude=None, latitude=None, distance=10000
        )
        store.input(with_search_clause_protocol)

        extracted_filters_protocol = (
            await self._get_extracted_filters_protocol(conn, test_case)
        )
        store.input(extracted_filters_protocol)
        search_query = extracted_filters_protocol.filters.search

        with_filters_clause_protocol = (
            await self._get_with_filters_clause_protocol(
                extracted_filters_protocol
            )
        )
        store.input(with_filters_clause_protocol)

        result = await store.output()
        hits = result.hits
        assert hits

        if test_case in (
            'search_query_matches_region_name',
            'search_query_partially_in_region_name',
            'search_query_is_similar_to_region_name',
        ):
            for hit in hits:
                venue_id = hit.get('venue_id')
                venue_region_name = await conn.fetchval(
                    """
                    select  g.region
                    from    venue v
                    join    geo g on v.geo_id = g.geo_id
                    where   v.venue_id = $1;
                    """,
                    venue_id,
                )
                assert venue_region_name
                if test_case != 'search_query_is_similar_to_region_name':
                    assert search_query.lower() in venue_region_name.lower()
                else:
                    assert (
                        fuzz.ratio(
                            venue_region_name.lower(),
                            search_query.lower(),
                        )
                        > 50
                    )

            return

        if test_case not in ('no_search_query'):
            for hit in hits:
                try:
                    if (
                        test_case
                        != 'search_query_partially_matches_location_name'
                    ):
                        assert (
                            fuzz.ratio(
                                hit.get('city', '').lower(),
                                search_query.lower(),
                            )
                            > 50
                        )
                    else:
                        assert (
                            search_query.lower() in hit.get('city', '').lower()
                        )
                except AssertionError:
                    try:
                        if (
                            test_case
                            == 'search_query_is_similar_to_location_name'
                        ):
                            assert (
                                fuzz.ratio(
                                    hit.get('venue_name', '').lower(),
                                    search_query.lower(),
                                )
                                > 50
                            )
                        else:
                            assert (
                                search_query.lower()
                                in hit.get('venue_name', '').lower()
                            )
                    except AssertionError:
                        spaces = hit.get('spaces')
                        assert spaces
                        for space in spaces:
                            if (
                                test_case
                                != 'search_query_partially_matches_space_name'
                            ):
                                assert (
                                    fuzz.ratio(
                                        space.get('internal_name', '').lower(),
                                        search_query.lower(),
                                    )
                                    > 50
                                )
                            else:
                                assert (
                                    search_query.lower()
                                    in space.get('internal_name', '').lower()
                                )
