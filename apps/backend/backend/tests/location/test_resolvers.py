"""
backend.tests.location.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.apps.location.types import LocationType


@pytest.mark.asyncio
class TestGetAllLocationsQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/location/queries/all_locations.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'entity_type_city',
            'entity_type_region',
            'has_location',
        ],
    )
    async def test_get_all_locations_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        test_case,
    ):
        entity_type_test_case_map = {
            'entity_type_region': LocationType.REGION,
        }
        entity_type = entity_type_test_case_map.get(
            test_case, LocationType.CITY
        )

        variables = {
            'entity_type': entity_type.value,
            'location': None
            if test_case != 'has_location'
            else {'latitude': 52.3559077, 'longitude': 4.90940},
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )

        assert result['data']['get_all_locations']

        entities = result['data']['get_all_locations']['result']
        assert entities

        if test_case == 'has_location':
            assert len(entities)

        # test the `cities` sub-resolver works fine
        if test_case == 'entity_type_region':
            for region in entities:
                assert region['cities']['result']
                assert not region['venues']['result']

        # test the `venues` sub-resolver works fine
        if test_case == 'entity_type_city':
            for city in entities:
                assert not city['cities']['result']
                assert isinstance(
                    city['venues']['result'], list
                )  # must be empty as well if city has no active venues


@pytest.mark.asyncio
class TestGetSpecificLocationQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/location/queries/get_specific_location.gql'

    @pytest.mark.parametrize(
        'slug,has_cities,has_venues',
        [
            # region slug
            ('/noord-holland', True, False),
            # city slug
            ('/noord-holland/amsterdam', False, True),
        ],
    )
    async def test_get_specific_location_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        slug,
        has_cities,
        has_venues,
    ):
        variables = {
            'slug': slug,
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )
        result = result['data']['get_specific_location']
        assert result
        assert result['seo_entity_slug'] == slug

        if has_cities:
            assert result['cities']['result']
            for city in result['cities']['result']:
                assert city['seo_entity_type'] == LocationType.CITY.value
                assert slug in city['seo_entity_slug']
                assert city['seo']['h1']
                assert city['faqs']
                assert city['seo_extra']
            assert result['cities']['page']
            assert result['cities']['size']
            assert result['cities']['total_pages']

            assert not result['venues']['result']
            assert not result['seo']
            assert not result['faqs']
            assert not result['seo_extra']

        if has_venues:
            assert result['venues']['result']
            assert result['venues']['page']
            assert result['venues']['size']
            assert result['venues']['total_pages']

            assert not result['cities']['result']


@pytest.mark.asyncio
class TestGetSpecificCityWithTagQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/location/queries/get_specific_city_with_tag.gql'

    async def test_get_specific_city_with_tag_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        tag_and_city_slug = await conn.fetchrow(
            """
            select  sc.seo_city_slug
            ,       tt.nl
            from    seo_city sc
            join    geo g on sc.seo_city_id = g.seo_city_id
            join    venue v on g.geo_id = v.geo_id
            join    "space" s on v.venue_id = s.venue_id
            join    venue_tag vt on v.venue_id = vt.venue_id
            join    tag t on vt.tag_id = t.tag_id
            join    tag_translation tt on t.tag_id = tt.tag_id
            where   vt.is_active = true
            and     s.is_active = true
            order by random()
            limit   1;
            """
        )
        assert tag_and_city_slug

        variables = {
            'slug': tag_and_city_slug['seo_city_slug'],
            'tag': tag_and_city_slug['nl'],
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )

        assert result['data']['get_specific_location']
        assert (
            result['data']['get_specific_location']['seo_entity_slug']
            == tag_and_city_slug['seo_city_slug']
        )
        assert result['data']['get_specific_location']['venues']['result']
        for venue in result['data']['get_specific_location']['venues'][
            'result'
        ]:
            assert venue['venue_tags']
            venue_tags = [tag['nl'] for tag in venue['venue_tags']]
            assert tag_and_city_slug['nl'] in venue_tags


@pytest.mark.asyncio
class TestGetMainMenuDataQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/location/queries/get_main_menu_data.gql'

    async def test_get_main_menu_data_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        assert not result.get('errors')
        assert result['data']['get_main_menu_data']
        popular_cities = result['data']['get_main_menu_data']['cities']
        assert popular_cities
        for city in popular_cities:
            assert city['title']
            assert city['to']

        popular_regions = result['data']['get_main_menu_data']['regions']
        assert popular_regions
        for region in popular_regions:
            assert region['title']
            assert region['to']
