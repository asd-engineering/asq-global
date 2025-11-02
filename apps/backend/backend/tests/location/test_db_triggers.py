"""
backend.tests.location.test_db_triggers
"""

import pytest
from slugify import slugify

from backend.apps.location.types import LocationType


@pytest.mark.asyncio
class TestCounterTriggers:
    @staticmethod
    async def _get_seo_city(conn, space_id):
        seo_city = await conn.fetchrow(
            """
            select  sc.*
            from    seo_city sc
            join    geo g on sc.seo_city_id = g.seo_city_id
            join    venue v on g.geo_id = v.geo_id
            join    "space" sp on v.venue_id = sp.venue_id
            where   sp.space_id = $1
            limit   1;
            """,
            space_id,
        )
        assert seo_city
        return seo_city

    @staticmethod
    async def _get_seo_region(conn, space_id):
        seo_region = await conn.fetchrow(
            """
            select  sr.*
            from    seo_region sr
            join    seo_city sc on sr.seo_region_id = sc.seo_region_id
            join    geo g on sc.seo_city_id = g.seo_city_id
            join    venue v on g.geo_id = v.geo_id
            join    "space" sp on v.venue_id = sp.venue_id
            where   sp.space_id = $1
            limit   1;
            """,
            space_id,
        )
        assert seo_region
        return seo_region

    async def test_counter_incremented_on_space_activation(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection

        inactive_space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    geo g on v.geo_id = g.geo_id
            join    seo_city sc on g.seo_city_id = sc.seo_city_id
            join    seo_region sr on sc.seo_region_id = sr.seo_region_id
            where   s.is_active is false
            order by random()
            limit   1;
            """
        )
        assert inactive_space

        seo_city = await self._get_seo_city(conn, inactive_space['space_id'])
        city_counter = seo_city['counter']

        seo_region = await self._get_seo_region(
            conn, inactive_space['space_id']
        )
        region_counter = seo_region['counter']

        # activate space
        await conn.execute(
            """
            update  "space" s
            set     is_active = true
            where   s.space_id = $1;
            """,
            inactive_space['space_id'],
        )

        # check the SEO counter has been incremented by 1
        seo_city = await self._get_seo_city(conn, inactive_space['space_id'])
        city_new_counter = seo_city['counter']
        assert city_new_counter == city_counter + 1

        seo_region = await self._get_seo_region(
            conn, inactive_space['space_id']
        )
        region_new_counter = seo_region['counter']
        assert region_new_counter == region_counter + 1

    async def test_counter_decremented_on_space_deactivation(
        self,
        db_protocol_rollback,
    ):
        conn = db_protocol_rollback.connection

        active_space = await conn.fetchrow(
            """
            select  s.*
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    geo g on v.geo_id = g.geo_id
            join    seo_city sc on g.seo_city_id = sc.seo_city_id
            join    seo_region sr on sc.seo_region_id = sr.seo_region_id
            where   s.is_active is true
            order by random()
            limit   1;
            """
        )
        assert active_space

        seo_city = await self._get_seo_city(conn, active_space['space_id'])
        city_counter = seo_city['counter']

        seo_region = await self._get_seo_region(conn, active_space['space_id'])
        region_counter = seo_region['counter']

        # deactivate space
        await conn.execute(
            """
            update  "space" s
            set     is_active = false
            where   s.space_id = $1;
            """,
            active_space['space_id'],
        )

        # check the SEO counter has been decremented by 1
        seo_city = await self._get_seo_city(conn, active_space['space_id'])
        city_new_counter = seo_city['counter']
        assert city_new_counter == city_counter - 1

        seo_region = await self._get_seo_region(conn, active_space['space_id'])
        region_new_counter = seo_region['counter']
        assert region_new_counter == region_counter - 1


@pytest.mark.asyncio
class TestSeoRecordInsertion:
    @staticmethod
    async def _get_seo_records_number(conn, entity_type):
        if entity_type == LocationType.REGION:
            return await conn.fetchval(
                """
                select  count(1)
                from    seo_region;
                """
            )

        return await conn.fetchval(
            """
            select  count(1)
            from    seo_city;
            """,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'brand_new_geo_inserted',
            'new_geo_with_the_same_city',
            'new_geo_with_the_same_city_but_different_region',
        ],
    )
    async def test_city_seo_record_insertion(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        city_name = 'Test city'
        region_name = 'Test region'
        entity_type = LocationType.CITY

        if test_case in (
            'new_geo_with_the_same_city',
            'new_geo_with_the_same_city_but_different_region',
        ):
            existing_geo = await conn.fetchrow(
                """
                select * from geo order by random() limit 1;
                """
            )
            assert existing_geo

            city_name = existing_geo['city']

            if test_case == 'new_geo_with_the_same_city':
                region_name = existing_geo['region']

        city_slug = f'/{slugify(region_name)}/{slugify(city_name)}'

        seo_records_number = await self._get_seo_records_number(
            conn, entity_type.value
        )
        assert seo_records_number

        # insert new geo record
        geo = await conn.fetchrow(
            """
            insert into geo(
                place_id, latitude, longitude, city, street, street_number, region, address, postal_code,
                geom, country_code
            )
            select  'ChIJC1QPOU5wxkcRRNrFBWOLAc1'
            ,       52.12085979999999807
            ,       4.99749189999999998
            ,       $1
            ,       'Test street'
            ,       '1'
            ,       $2
            ,       'Test address'
            ,       'Test postal code'
            ,       ST_SetSRID(ST_MakePoint(52.12085979999999807, 4.99749189999999998), 4326) as geom
            ,       'NL'
            returning *;
            """,
            city_name,
            region_name,
        )
        assert geo

        new_seo_records_number = await self._get_seo_records_number(
            conn, entity_type.value
        )

        seo_record = None

        if test_case in (
            'brand_new_geo_inserted',
            'new_geo_with_the_same_city_but_different_region',
        ):
            # check the seo record was successfully inserted
            assert new_seo_records_number == seo_records_number + 1

            seo_record = await conn.fetchrow(
                """
                select * from seo_city order by ts_created desc limit 1;
                """
            )
        elif test_case == 'new_geo_with_the_same_city':
            # check the seo entities number has not been increased
            assert new_seo_records_number == seo_records_number

            seo_record = await conn.fetchrow(
                """
                select * from seo_city where seo_city_name ->> 'nl' = $1 limit 1;
                """,
                city_name,
            )

        assert seo_record
        assert seo_record['seo_city_name']['nl'] == geo['city']

        # check the seo record slug has been set correctly
        assert seo_record['seo_city_slug'] == city_slug

        if test_case != 'new_geo_with_the_same_city':
            # check the geo record reference to SEO city was successfully inserted
            seo_city_reference = await conn.fetchval(
                """
                select  g.seo_city_id
                from    geo g
                where   g.geo_id = $1;
                """,
                geo['geo_id'],
            )
            assert seo_city_reference

    @pytest.mark.parametrize(
        'test_case',
        [
            'brand_new_geo_inserted',
            'new_geo_with_the_same_region',
        ],
    )
    async def test_region_seo_record_insertion(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection
        region_name = 'Test region'
        entity_type = LocationType.REGION

        if test_case == 'new_geo_with_the_same_region':
            existing_geo = await conn.fetchrow(
                """
                select * from geo order by random() limit 1;
                """
            )
            assert existing_geo

            region_name = existing_geo['region']

        region_slug = f'/{slugify(region_name)}'

        seo_records_number = await self._get_seo_records_number(
            conn, entity_type.value
        )
        assert seo_records_number

        # insert new geo record
        geo = await conn.fetchrow(
            """
            insert into geo(
                place_id, latitude, longitude, city, street, street_number, region, address, postal_code,
                geom, country_code
            )
            select  'ChIJC1QPOU5wxkcRRNrFBWOLAc1'
            ,       52.12085979999999807
            ,       4.99749189999999998
            ,       'Test city'
            ,       'Test street'
            ,       '1'
            ,       $1
            ,       'Test address'
            ,       'Test postal code'
            ,       ST_SetSRID(ST_MakePoint(52.12085979999999807, 4.99749189999999998), 4326) as geom
            ,       'NL'
            returning *;
            """,
            region_name,
        )
        assert geo

        new_seo_records_number = await self._get_seo_records_number(
            conn, entity_type.value
        )

        seo_record = None

        if test_case == 'brand_new_geo_inserted':
            # check the seo record was successfully inserted
            assert new_seo_records_number == seo_records_number + 1

            seo_record = await conn.fetchrow(
                """
                select * from seo_region order by ts_created desc limit 1;
                """
            )
        elif test_case == 'new_geo_with_the_same_region':
            # check the seo entities number has not been increased
            assert new_seo_records_number == seo_records_number

            seo_record = await conn.fetchrow(
                """
                select * from seo_region where seo_region_name ->> 'nl' = $1 limit 1;
                """,
                region_name,
            )

        assert seo_record
        assert seo_record['seo_region_name']['nl'] == geo['region']

        # check the seo record slug has been set correctly
        assert seo_record['seo_region_slug'] == region_slug


@pytest.mark.asyncio
class TestTriggerGeoRecordInserted:
    @pytest.mark.parametrize(
        'test_case',
        [
            'geo_of_existing_city',
            'geo_of_a_new_city',
        ],
    )
    async def test_insert_seo_record(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        test_case_city_map = {
            'geo_of_existing_city': 'Amsterdam',
            'geo_of_a_new_city': 'Naarden',
        }

        city = test_case_city_map[test_case]

        geo_details = {
            'place_id': 'ChIJ42-704oJxkcR9bYsmiWrkHY'
            if test_case != 'geo_of_a_new_city'
            else 'ChIJa9yVg5kTxkcR9mWvaRUzRxg',
            'longitude': 4.8914709,
            'latitude': 52.3476959,
            'city': city,
            'street': 'Scheldestraat',
            'street_number': '11',
            'region': 'Noord-Holland',
            'address': 'Scheldestraat 11, 1078 GD Amsterdam, Nederland',
            'postal_code': '1078 GD',
            'country_code': 'NL',
        }

        geo = await conn.fetchrow_b(
            """
            insert into geo(
                place_id, latitude, longitude, city, street, street_number, region, address, postal_code, country_code,
                geom
            )
            select  :place_id::varchar
            ,       :latitude::float
            ,       :longitude::float
            ,       :city::varchar
            ,       :street::varchar
            ,       :street_number::varchar
            ,       :region::varchar
            ,       :address::varchar
            ,       :postal_code::varchar
            ,       :country_code::varchar
            ,       ST_SetSRID (ST_MakePoint (:longitude::float, :latitude::float), 4326) as geom
            returning *;
            """,
            **geo_details,
        )
        assert geo
        assert geo['city'] == city

        seo_city_id = await conn.fetchval(
            """
            select seo_city_id from seo_city where seo_city_name ->> 'en' = $1::varchar limit 1;
            """,
            city,
        )
        assert seo_city_id

        assert geo['seo_city_id'] == seo_city_id
