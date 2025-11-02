"""
backend.tests.location.test_stores
"""

import math

import pytest

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.base.validators.models import PaginationModel
from backend.apps.geo.extractors.protocols import (
    ExtractedLocationProtocol,
    ExtractedGeoIdProtocol,
)
from backend.apps.location.extractors.protocols import (
    ExtractedSeoEntityTypeProtocol,
    ExtractedSeoEntitySlugProtocol,
    ExtractedCitySeoProtocol,
    ExtractedLocationIdProtocol,
)
from backend.apps.location.stores.all_popular_locations import (
    AllPopularLocations,
)
from backend.apps.location.stores.all_seo_entities import (
    AllSeoEntities,
    AllSeoRegionCities,
)
from backend.apps.location.stores.all_venues import AllSeoCityVenues
from backend.apps.location.stores.protocols import (
    SeoEntitiesProtocol,
    SeoEntityProtocol,
    SeoCityVenuesProtocol,
    LocationSeoProtocol,
    LocationFaqsProtocol,
    LocationSeoExtraProtocol,
    AllPopularLocationsProtocol,
)
from backend.apps.location.stores.specific_entity import (
    SpecificSeoEntity,
    SpecificSeoCityByGeoId,
    SpecificSeoRegionByGeoId,
)
from backend.apps.location.stores.specific_location_faqs import (
    SpecificLocationFaqs,
)
from backend.apps.location.stores.specific_location_seo import (
    SpecificLocationSeo,
)
from backend.apps.location.stores.specific_location_seo_extra import (
    SpecificLocationSeoExtra,
)
from backend.apps.location.stores.updated_city_seo import UpdatedCitySeo
from backend.apps.location.types import LocationType
from backend.apps.location.validators.models import CitySeoInputModel
from backend.apps.venue_tag.extractors.protocols import (
    ExtractedVenueTagProtocol,
)
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestAllSeoEntities:
    @pytest.mark.parametrize(
        'test_case',
        [
            'all_entities_by_type_city',
            'all_entities_by_type_region',
            'has_pagination_first_page',
            'has_pagination_second_page',
            'has_pagination_invalid_page',
            'has_location_provided',  # must have only 4 results ordered by the geo
            'show_all_cities',
        ],
    )
    async def test_all_seo_entities(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        page_number_test_case_map = {
            'has_pagination_second_page': 2,
            'has_pagination_invalid_page': 1000,
        }

        entity_type_test_case_map = {
            'all_entities_by_type_region': LocationType.REGION.value,
        }

        location_test_case_map = {
            'has_location_provided': {
                'latitude': 52.3559077,
                'longitude': 4.90940,
            }
        }

        store = AllSeoEntities()
        page = page_number_test_case_map.get(test_case, 1)
        size = 5
        pagination = {'page': page, 'size': size}

        if test_case == 'show_all_cities':
            pagination['page'] = 1
            pagination['size'] = 1000

        location = location_test_case_map.get(test_case)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_location_protocol = ExtractedLocationProtocol(
            location=location
        )
        store.input(extracted_location_protocol)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.NL
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            pagination=PaginationModel(**pagination)
        )
        store.input(extracted_pagination_protocol)
        assert not store.is_active()

        entity_type = entity_type_test_case_map.get(
            test_case, LocationType.CITY.value
        )

        extracted_seo_entity_protocol = ExtractedSeoEntityTypeProtocol(
            seo_entity_type=entity_type,
            show_all=test_case == 'show_all_cities',
        )
        store.input(extracted_seo_entity_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SeoEntitiesProtocol)

        # check the response has valid entity types
        for entity in result.result:
            # check the SEO entity type
            assert entity.seo_entity_type == entity_type
            if test_case != 'show_all_cities':
                # check the counter for the entity is > 0
                assert entity.counter

        # check the response has valid pagination structure
        if test_case in (
            'has_pagination_first_page',
            'has_pagination_second_page',
        ):
            assert result.result

            all_regions = await conn.fetch(
                """
                select	sr.*
                ,       sr.seo_region_id as seo_entity_id
                from    seo_region sr
                where   sr.counter > 0
                order by sr.counter desc, sr.seo_region_name
                """,
            )
            all_cities = await conn.fetch(
                """
                select	sc.*
                ,       sc.seo_city_id as seo_entity_id
                from    seo_city sc
                where   sc.counter > 0
                order   by sc.counter desc, sc.seo_city_name
                """,
            )
            all_records = (
                all_regions
                if entity_type == LocationType.REGION.value
                else all_cities
            )
            total_records = len(all_records)
            total_pages = math.ceil(total_records / size)

            assert len(result.result) == size
            assert result.page == page
            assert result.size == size
            assert result.total_pages == total_pages
            result_ids = [entity.seo_entity_id for entity in result.result]
            expected_ids = [
                entity['seo_entity_id'] for entity in all_records[:size]
            ]

            if test_case == 'has_pagination_second_page':
                expected_ids = [
                    entity['seo_entity_id']
                    for entity in all_records[size : size * page]
                ]

            assert sorted(result_ids) == sorted(expected_ids)
        elif test_case == 'has_pagination_invalid_page':
            assert not result.result
            assert result.page == page
            assert result.size == size
        elif test_case == 'has_location_provided':
            assert result.result
            assert result.page == page
            assert result.size == 4

            # check the first object in result is the nearest point to Amsterdam (must be Amsterdam)
            first_point = result.result[0]
            assert first_point.seo_entity_name == 'Amsterdam'
        elif test_case == 'show_all_cities':
            assert len(result.result) == await conn.fetchval(
                """
                select count(1) from seo_city;
                """
            )


@pytest.mark.asyncio
class TestAllSeoRegionCities:
    @pytest.mark.parametrize(
        'test_case',
        [
            'all_cities_by_valid_region_slug',
            'all_cities_by_valid_city_slug',  # must return empty array
            'invalid_region_slug',  # must return empty array
            'has_pagination_first_page',
            'has_pagination_second_page',
            'has_pagination_invalid_page',
        ],
    )
    async def test_all_seo_region_cities(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        page_number_test_case_map = {
            'has_pagination_second_page': 2,
            'has_pagination_invalid_page': 1000,
        }

        default_slug = '/noord-holland'
        slug_test_case_map = {
            'all_cities_by_valid_city_slug': '/noord-holland/amsterdam',
            'invalid_region_slug': '/invalid-slug',
        }

        store = AllSeoRegionCities()
        page = page_number_test_case_map.get(test_case, 1)
        size = 5
        pagination = {'page': page, 'size': size}

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.NL
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            pagination=PaginationModel(**pagination)
        )
        store.input(extracted_pagination_protocol)
        assert not store.is_active()

        slug = slug_test_case_map.get(test_case, default_slug)
        extracted_seo_entity_slug_protocol = ExtractedSeoEntitySlugProtocol(
            slug=slug
        )
        store.input(extracted_seo_entity_slug_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SeoEntitiesProtocol)

        # check the response has valid entity types
        for entity in result.result:
            # check the location type
            assert entity.seo_entity_type == LocationType.CITY.value
            # check the counter for the entity is > 0
            assert entity.counter

        # check the response has valid pagination structure
        if test_case in (
            'has_pagination_first_page',
            'has_pagination_second_page',
        ):
            assert result.result

            all_records = await conn.fetch(
                """
                select	sc.*
                from    seo_city sc
                join    seo_region sr on sc.seo_region_id = sr.seo_region_id
                where   sc.counter > 0 and sr.seo_region_slug = $1
                order by sc.counter desc, sc.seo_city_name;
                """,
                slug,
            )
            total_records = len(all_records)
            total_pages = math.ceil(total_records / size)

            assert len(result.result) <= size
            assert result.page == page
            assert result.size == size
            assert result.total_pages == total_pages
            result_ids = [entity.seo_entity_id for entity in result.result]
            expected_ids = [
                entity['seo_city_id'] for entity in all_records[:size]
            ]

            if test_case == 'has_pagination_second_page':
                expected_ids = [
                    entity['seo_city_id']
                    for entity in all_records[size : size * page]
                ]

            assert sorted(result_ids) == sorted(expected_ids)
        elif test_case == 'has_pagination_invalid_page':
            assert not result.result
            assert result.page == page
            assert result.size == size
        elif test_case in (
            'all_cities_by_valid_city_slug',
            'invalid_region_slug',
        ):
            assert not result.result
            assert result.page == 1


@pytest.mark.asyncio
class TestSpecificSeoEntity:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('get_region_entity', not_raises(Exception)),
            ('get_city_entity', not_raises(Exception)),
            ('invalid_slug', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_seo_entity(
        self,
        db_protocol_rollback,
        test_case,
        expected_error,
    ):
        test_case_slug_map = {
            'get_region_entity': '/noord-holland',
            'get_city_entity': '/noord-holland/amsterdam',
            'invalid_slug': '/noord-holland/amsterdam/something',
        }

        store = SpecificSeoEntity()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        locale = LocaleType.NL
        extracted_locale_protocol = ExtractedLocaleProtocol(locale=locale)
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        slug = test_case_slug_map.get(test_case)
        extracted_seo_entity_slug_protocol = ExtractedSeoEntitySlugProtocol(
            slug=slug
        )
        store.input(extracted_seo_entity_slug_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SeoEntityProtocol)
            assert result.seo_entity


@pytest.mark.asyncio
class TestAllSeoCityVenues:
    @pytest.mark.parametrize(
        'test_case',
        [
            'city_has_venues',
            'city_has_venues_and_pagination',
            'city_has_no_venues',
            'region_slug_provided',  # must return empty array
            'venue_tag_provided',
        ],
    )
    async def test_all_seo_city_venues(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        slug_test_case_map = {
            'region_slug_provided': '/noord-holland',
        }

        store = AllSeoCityVenues()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        random_active_venue_tag = await conn.fetchrow(
            """
            select  tt.nl, sc.seo_city_slug
            from    venue_tag vt
            join    tag_translation tt on vt.tag_id = tt.tag_id
            join    tag t on vt.tag_id = t.tag_id
            join    venue v on vt.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            join    geo g on v.geo_id = g.geo_id
            join    seo_city sc on g.seo_city_id = sc.seo_city_id
            join    working_time wt on v.venue_id = wt.venue_id
            where   vt.is_active is true
            and     v.is_active is true
            and     s.is_active is true
            limit   1;
            """
        )
        venue_tag = random_active_venue_tag['nl']
        extracted_venue_tag_protocol = ExtractedVenueTagProtocol(
            venue_tag=venue_tag if test_case == 'venue_tag_provided' else None
        )
        store.input(extracted_venue_tag_protocol)
        assert not store.is_active()

        slug = slug_test_case_map.get(
            test_case, random_active_venue_tag['seo_city_slug']
        )
        extracted_seo_entity_slug_protocol = ExtractedSeoEntitySlugProtocol(
            slug=slug
        )
        store.input(extracted_seo_entity_slug_protocol)
        assert not store.is_active()

        pagination = {'page': 1, 'size': settings.PAGINATION_DEFAULT_PAGE_SIZE}
        if test_case == 'city_has_venues_and_pagination':
            pagination = {'page': 1, 'size': 2}
        extracted_pagination_protocol = ExtractedPaginationProtocol(
            pagination=PaginationModel(**pagination)
        )
        store.input(extracted_pagination_protocol)
        assert store.is_active()

        # deactivate all spaces in the city with provided slug
        if test_case == 'city_has_no_venues':
            await conn.execute(
                """
                update  "space" s
                set     is_active = false;
                """
            )

        result = await store.output()
        assert isinstance(result, SeoCityVenuesProtocol)

        if test_case in ('region_slug_provided', 'city_has_no_venues'):
            assert not result.result
        elif test_case in (
            'city_has_venues',
            'city_has_venues_and_pagination',
            'venue_tag_provided',
        ):
            assert result.result

            if test_case == 'venue_tag_provided':
                for venue in result.result:
                    assert venue.venue_images
                    venue_tags = await conn.fetch(
                        """
                        select  tt.nl
                        from    tag_translation tt
                        join    tag t on tt.tag_id = t.tag_id
                        join    venue_tag vt on t.tag_id = vt.tag_id
                        where   vt.venue_id = $1;
                        """,
                        venue.venue_id,
                    )
                    assert venue_tag in [tag['nl'] for tag in venue_tags]

        assert result.page
        assert result.size
        assert result.total_pages


@pytest.mark.asyncio
class TestSpecificSeoCityByGeoId:
    async def test_specific_seo_city_by_geo_id(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificSeoCityByGeoId()

        geo = await conn.fetchrow(
            """
            select  g.*
            from    geo g
            order by random()
            limit   1;
            """
        )
        assert geo

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_geo_id_protocol = ExtractedGeoIdProtocol(
            geo_id=geo['geo_id']
        )
        store.input(extracted_geo_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SeoEntityProtocol)
        assert result.seo_entity
        assert result.seo_entity.seo_entity_name == geo['city']


@pytest.mark.asyncio
class TestSpecificSeoRegionByGeoId:
    async def test_specific_seo_region_by_geo_id(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificSeoRegionByGeoId()

        geo = await conn.fetchrow(
            """
            select  g.*
            from    geo g
            order by random()
            limit   1;
            """
        )
        assert geo

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_geo_id_protocol = ExtractedGeoIdProtocol(
            geo_id=geo['geo_id']
        )
        store.input(extracted_geo_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SeoEntityProtocol)
        assert result.seo_entity
        assert result.seo_entity.seo_entity_name == geo['region']


@pytest.mark.asyncio
class TestUpdatedCitySeo:
    _new_h1: str = 'new h1'
    _new_h2: str = 'new h2'
    _new_seo_description: str = 'new seo description'

    async def _get_extracted_city_seo_protocol(self, conn, test_case):
        city = await conn.fetchrow(
            """
            select  sc.*
            from    seo_city sc
            order   by random()
            limit   1;
            """
        )
        assert city

        city_seo_details = {
            'city_id': city['seo_city_id'],
            'h1': self._new_h1 if test_case != 'h1_is_missing' else None,
            'h2': self._new_h2 if test_case != 'h2_is_missing' else None,
            'description': self._new_seo_description
            if test_case != 'seo_description_is_missing'
            else None,
        }

        return ExtractedCitySeoProtocol(
            seo=CitySeoInputModel(**city_seo_details)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path_user_locale_nl',
            'happy_path_user_locale_en',
            'h1_is_missing',
            'h2_is_missing',
            'seo_description_is_missing',
        ],
    )
    async def test_updated_city_seo(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        store = UpdatedCitySeo()
        default_locale = LocaleType.NL

        if test_case == 'happy_path_user_locale_en':
            default_locale = LocaleType.EN

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_city_seo_protocol = (
            await self._get_extracted_city_seo_protocol(conn, test_case)
        )
        store.input(extracted_city_seo_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, LocationSeoProtocol)

        if test_case == 'h2_is_missing':
            assert result.seo.h2 is not None and result.seo.h2 != self._new_h2
        else:
            assert result.seo.h2 == self._new_h2

        if test_case == 'h1_is_missing':
            assert result.seo.h1 is not None and result.seo.h1 != self._new_h1
        else:
            assert result.seo.h1 == self._new_h1

        if test_case == 'seo_description_is_missing':
            assert (
                result.seo.description is not None
                and result.seo.description != self._new_seo_description
            )
        else:
            assert result.seo.description == self._new_seo_description

        assert (
            result.seo.language == LocaleType.NL
            if test_case != 'happy_path_user_locale_en'
            else LocaleType.EN
        )


@pytest.mark.asyncio
class TestSpecificLocationSeo:
    @staticmethod
    async def _get_extracted_location_id_protocol(test_case, conn):
        location_id = await conn.fetchval(
            """
            select  sc.seo_city_id
            from    seo_city sc
            join    city_seo cs on cs.city_id = sc.seo_city_id
            order   by random()
            limit   1;
            """
        )
        assert location_id
        return ExtractedLocationIdProtocol(location_id=location_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'seo_for_nl_locale',
            'seo_for_en_locale',
        ],
    )
    async def test_specific_location_seo(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificLocationSeo()
        default_locale = LocaleType.NL

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'seo_for_en_locale':
            default_locale = LocaleType.EN

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_location_id_protocol = (
            await self._get_extracted_location_id_protocol(test_case, conn)
        )
        store.input(extracted_location_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, LocationSeoProtocol)
        assert result.seo
        assert result.seo.h1 == await conn.fetchval(
            """
            select  cs.h1
            from    city_seo cs
            where   cs.city_id = $1
            and     cs.language = $2;
            """,
            result.seo.location_id,
            default_locale.value.lower(),
        )


@pytest.mark.asyncio
class TestSpecificLocationFaqs:
    @staticmethod
    async def _get_extracted_location_id_protocol(test_case, conn):
        location_id = await conn.fetchval(
            """
            select  sc.seo_city_id
            from    seo_city sc
            join    city_faq cf on cf.city_id = sc.seo_city_id
            order   by random()
            limit   1;
            """
        )
        assert location_id

        if test_case == 'no_faqs':
            await conn.execute(
                """
                delete from city_faq where city_id = $1;
                """,
                location_id,
            )
        return ExtractedLocationIdProtocol(location_id=location_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'faqs_for_nl_locale',
            'faqs_for_en_locale',
            'no_faqs',
        ],
    )
    async def test_specific_location_faqs(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificLocationFaqs()
        default_locale = LocaleType.NL

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'faqs_for_en_locale':
            default_locale = LocaleType.EN

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_location_id_protocol = (
            await self._get_extracted_location_id_protocol(test_case, conn)
        )
        store.input(extracted_location_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, LocationFaqsProtocol)
        assert bool(result.faqs) == (test_case != 'no_faqs')


@pytest.mark.asyncio
class TestSpecificLocationSeoExtra:
    @staticmethod
    async def _get_extracted_location_id_protocol(test_case, conn):
        location_id = await conn.fetchval(
            """
            select  sc.seo_city_id
            from    seo_city sc
            join    city_seo_extra cse on cse.city_id = sc.seo_city_id
            order   by random()
            limit   1;
            """
        )
        assert location_id

        if test_case == 'no_seo_extra':
            await conn.execute(
                """
                delete from city_seo_extra where city_id = $1;
                """,
                location_id,
            )
        return ExtractedLocationIdProtocol(location_id=location_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'seo_extra_for_nl_locale',
            'seo_extra_for_en_locale',
            'no_seo_extra',
        ],
    )
    async def test_specific_location_seo_extra(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificLocationSeoExtra()
        default_locale = LocaleType.NL

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'seo_extra_for_en_locale':
            default_locale = LocaleType.EN

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=default_locale
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_location_id_protocol = (
            await self._get_extracted_location_id_protocol(test_case, conn)
        )
        store.input(extracted_location_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, LocationSeoExtraProtocol)
        assert bool(result.seo_extra) == (test_case != 'no_seo_extra')


@pytest.mark.asyncio
class TestAllPopularLocations:
    async def test_all_popular_locations(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        store = AllPopularLocations()

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AllPopularLocationsProtocol)
        assert result.cities
        assert result.regions
