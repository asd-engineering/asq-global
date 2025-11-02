"""
backend.tests.geo.test_stores
"""

import json
import uuid

import pytest
from googlemaps import Client

from backend.apps.account.types import LocaleType
from backend.apps.coc.models import CoCModel
from backend.apps.coc.stores.protocols import CocDataProtocol
from backend.apps.geo.extractors.protocols import (
    ExtractedGeoIdProtocol,
    ExtractedPlacesAddressProtocol,
    ExtractedPlacesAutocompleteProtocol,
    ExtractedGoogleSessionTokenProtocol,
)
from backend.apps.geo.extractors.protocols import ExtractedPlacesIdsProtocol
from backend.apps.geo.stores.fetched_geocode import FetchedGeocode
from backend.apps.geo.stores.protocols import (
    FetchedGeocodeProtocol,
    SuggestedPlacesProtocol,
)
from backend.apps.geo.stores.fetched_places_info import FetchedPlacesInfo
from backend.apps.geo.stores.protocols import FetchedPlacesInfoProtocol
from backend.apps.geo.stores.saved_place import SavedPlace
from backend.apps.geo.stores.protocols import SavedPlaceProtocol
from backend.apps.geo.stores.specific_geo import SpecificGeoById
from backend.apps.geo.stores.specific_geo import SpecificGeoByPlaceId
from backend.apps.geo.stores.protocols import GeoProtocol
from backend.apps.geo.stores.suggested_autocomplete_places import (
    SuggestedAutocompletePlaces,
)
from backend.apps.geo.types import PlacesStatusType
from backend.main import settings
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import NotFoundError
from backend.utils.requests_mocks import (
    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
    MOCKED_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE,
    MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST,
    MOCKED_KVK_PROFILES,
)


@pytest.mark.asyncio
class TestSpecificGeoById:
    @staticmethod
    async def _get_extracted_geo_id_protocol(
        db_connected_protocol, is_fake=False
    ):
        if is_fake:
            return ExtractedGeoIdProtocol(geo_id=999999)

        async with db_connected_protocol.connection.acquire() as conn:
            geo_id = await conn.fetchval(
                """
                select  geo_id
                from    geo
                where   street is not null
                and     street_number is not null
                order by random()
                limit   1;
                """
            )
            assert geo_id
        return ExtractedGeoIdProtocol(geo_id=geo_id)

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_geo_by_id(
        self, db_connected_protocol, is_fake, expected_error
    ):
        store = SpecificGeoById()

        store.input(db_connected_protocol)
        assert not store.is_active()

        extracted_geo_id_protocol = await self._get_extracted_geo_id_protocol(
            db_connected_protocol, is_fake
        )
        store.input(extracted_geo_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, GeoProtocol)
            assert result.geo

            # check geo record has seo_entity_slug field
            assert result.geo.seo_entity_slug


@pytest.mark.asyncio
class TestSpecificGeoByPlaceId:
    @staticmethod
    async def _get_extracted_places_ids_protocol(
        db_connected_protocol, is_fake=False
    ):
        if is_fake:
            return ExtractedPlacesIdsProtocol(
                place_id='jngkjshhfskhk', finance_place_id=None
            )

        async with db_connected_protocol.connection.acquire() as conn:
            place_id = await conn.fetchval(
                """
                select  place_id
                from    geo
                where   street_number is not null
                and     street is not null
                order by random()
                limit   1;
                """
            )
            assert place_id

        return ExtractedPlacesIdsProtocol(
            place_id=place_id, finance_place_id=None
        )

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_geo_by_place_id(
        self, db_connected_protocol, is_fake, expected_error
    ):
        store = SpecificGeoByPlaceId()

        store.input(db_connected_protocol)
        assert not store.is_active()

        extracted_places_ids_protocol = (
            await self._get_extracted_places_ids_protocol(
                db_connected_protocol, is_fake
            )
        )
        store.input(extracted_places_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, GeoProtocol)
            assert result.geo


@pytest.mark.asyncio
class TestFetchedPlacesInfo:
    @staticmethod
    def _get_extracted_places_ids_protocol(financial_place_id):
        return ExtractedPlacesIdsProtocol(
            place_id=MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                'place_id'
            ],
            finance_place_id=financial_place_id,
        )

    @staticmethod
    def _coc_data_protocol():
        data = {
            'coc_id': 1,
            'coc': 71620850,
            'coc_json': MOCKED_KVK_PROFILES['71620850'],
            'last_check': None,
        }

        return CocDataProtocol(coc_data=CoCModel(**data))

    @pytest.mark.parametrize(
        'test_case',
        [
            'with_places_ids_protocol_and_without_financial_place',
            'with_places_ids_protocol_and_with_financial_place',
            'with_places_ids_protocol_and_with_different_financial_place',
            'with_coc_data',
            'with_cached_place_id',
            'with_cached_finance_place_id',
            'with_cached_organisation_address',
            'has_no_token_provided',
        ],
    )
    async def test_fetched_places_info(
        self,
        monkeypatch,
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        cache = mocked_aiohttp_request.app['redis']
        place_id = MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
            'place_id'
        ]
        organisation_address = '1018DR Amsterdam Nieuwe Keizersgracht 1 A'
        cache_key = f'place_id: {place_id}'

        if test_case == 'with_cached_place_id':
            await cache.set(
                cache_key,
                json.dumps({'raw': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE}),
            )
        elif test_case == 'with_cached_finance_place_id':
            cache_key = f'finance_place_id: {place_id}'
            await cache.set(
                cache_key,
                json.dumps({'raw': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE}),
            )
        elif test_case == 'with_cached_organisation_address':
            cache_key = f'organisation_address: {organisation_address}'
            await cache.set(
                cache_key,
                json.dumps(
                    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                        'place_id'
                    ]
                ),
            )

        store = FetchedPlacesInfo(request=mocked_aiohttp_request)

        monkeypatch.setattr(
            Client,
            'place',
            lambda *args, **kwargs: MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
        )
        monkeypatch.setattr(
            Client,
            'find_place',
            lambda *args, **kwargs: MOCKED_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE,
        )

        financial_place_id = None

        extracted_google_session_token_protocol = (
            ExtractedGoogleSessionTokenProtocol(
                google_session_token=str(uuid.uuid4())
                if test_case != 'has_no_token_provided'
                else None
            )
        )
        store.input(extracted_google_session_token_protocol)
        assert not store.is_active()

        if test_case in (
            'with_places_ids_protocol_and_without_financial_place',
            'with_places_ids_protocol_and_with_financial_place',
            'with_places_ids_protocol_and_with_different_financial_place',
            'with_cached_place_id',
            'with_cached_finance_place_id',
            'with_cached_organisation_address',
            'has_no_token_provided',
        ):
            if test_case in (
                'with_places_ids_protocol_and_with_financial_place',
                'with_cached_finance_place_id',
                'with_cached_organisation_address',
            ):
                financial_place_id = MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE[
                    'result'
                ]['place_id']
            elif (
                test_case
                == 'with_places_ids_protocol_and_with_different_financial_place'
            ):
                financial_place_id = MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE[
                    'result'
                ]['place_id'][::-1]

            extracted_place_ids_protocol = (
                self._get_extracted_places_ids_protocol(financial_place_id)
            )
            store.input(extracted_place_ids_protocol)
        else:
            coc_data_protocol = self._coc_data_protocol()
            store.input(coc_data_protocol)
        assert store.is_active()

        # disable env mocks
        settings.MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE = False
        settings.MOCK_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE = False

        result = await store.output()
        assert isinstance(result, FetchedPlacesInfoProtocol)

        assert (
            result.place_info['raw']
            == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE
        )

        if test_case != 'with_coc_data':
            assert result.finance_place_info
            assert (
                result.finance_place_info['raw']
                == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE
            )
        else:
            assert not result.finance_place_info

        # check the cache has cached geocode data
        assert await cache.get(cache_key)


@pytest.mark.asyncio
class TestSavedPlace:
    @staticmethod
    def _get_fetched_places_info_protocol(test_case):
        place_info = {
            'place_info': {
                'place_id': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'place_id'
                ],
                'longitude': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE[
                    'result'
                ]['geometry']['location']['lng'],
                'latitude': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'geometry'
                ]['location']['lat'],
                'city': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'address_components'
                ][3]['long_name'],
                'street': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'address_components'
                ][1]['long_name'],
                'street_number': (
                    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                        'address_components'
                    ][0]['long_name']
                ),
                'region': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'address_components'
                ][4]['long_name'],
                'address': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'formatted_address'
                ],
                'postal_code': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE[
                    'result'
                ]['address_components'][7]['long_name'],
            },
            'raw': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
        }
        if test_case == 'no_place_info':
            place_info = {}

        return FetchedPlacesInfoProtocol(
            place_info=place_info,
            finance_place_info=place_info,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'new_place_is_saved',
            'has_already_geo_with_such_place_id',
            'no_place_info',
        ],
    )
    async def test_saved_place(self, db_protocol_rollback, test_case):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'geo', is_cascade=True)

        store = SavedPlace()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        fetched_places_info_protocol = self._get_fetched_places_info_protocol(
            test_case
        )
        store.input(fetched_places_info_protocol)
        assert store.is_active()

        if test_case == 'has_already_geo_with_such_place_id':
            place_info = fetched_places_info_protocol.place_info['place_info']

            # insert geo record
            geo = await conn.fetchrow(
                """
                insert into geo(
                    place_id, longitude, latitude, city, street, street_number, region, address, postal_code, geom,
                    country_code
                )
                select  $1, $2::float, $3::float, $4, $5, $6, $7, $8, $9,
                        ST_SetSRID (ST_MakePoint ($2::float, $3::float), 4326), 'NL'
                returning *;
                """,
                place_info['place_id'],
                place_info['longitude'],
                place_info['latitude'],
                place_info['city'],
                place_info['street'],
                place_info['street_number'],
                place_info['region'],
                place_info['address'],
                place_info['postal_code'],
            )
            assert geo

            # change street number in the request
            fetched_places_info_protocol.place_info['place_info'][
                'street_number'
            ] = '2'

        result = await store.output()
        assert isinstance(result, SavedPlaceProtocol)

        if test_case == 'no_place_info':
            assert not result.place_geo
            assert not result.raw_data
            assert not result.is_saved
        else:
            assert result.place_geo
            assert result.raw_data
            assert result.is_saved

        geo_records_number = await conn.fetchval(
            """
            select count(1) from geo;
            """
        )

        if test_case == 'has_already_geo_with_such_place_id':
            # check the geo details were successfully updated
            assert result.place_geo.street_number == '2'
            assert geo_records_number == 1


@pytest.mark.asyncio
class TestFetchedGeocode:
    @pytest.mark.parametrize(
        'test_case',
        [
            'geocode_fetched_from_google',
            'geocode_fetched_from_cache',
        ],
    )
    async def test_fetched_geocode(
        self,
        monkeypatch,
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        cache = mocked_aiohttp_request.app['redis']
        address = MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
            'formatted_address'
        ]
        cache_key = f'geocode: {address}'

        if test_case == 'geocode_fetched_from_cache':
            await cache.set(
                cache_key,
                json.dumps([MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE]),
            )

        store = FetchedGeocode(request=mocked_aiohttp_request)

        extracted_places_address_protocol = ExtractedPlacesAddressProtocol(
            address=address
        )
        store.input(extracted_places_address_protocol)
        assert store.is_active()

        # disable env mocks
        settings.MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE = False

        monkeypatch.setattr(
            Client,
            'geocode',
            lambda *args, **kwargs: [MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE],
        )

        result = await store.output()
        assert isinstance(result, FetchedGeocodeProtocol)
        assert result.geocode
        assert (
            result.geocode[0]['result']
            == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result']
        )

        # check the cache has cached geocode data
        assert await cache.get(cache_key)


@pytest.mark.asyncio
class TestSuggestedAutocompletePlaces:
    @pytest.mark.parametrize(
        'test_case',
        [
            'fetch_suggestions_from_google',
            'fetch_suggestions_from_cache',
            'has_no_token_provided',
        ],
    )
    async def test_suggested_autocomplete_places(
        self,
        monkeypatch,
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        cache = mocked_aiohttp_request.app['redis']
        autocomplete_request = 'Amsterdam'
        cache_key = f'suggestions_nl: {autocomplete_request}'

        if test_case == 'fetch_suggestions_from_cache':
            await cache.set(
                cache_key, json.dumps(MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST)
            )

        store = SuggestedAutocompletePlaces(request=mocked_aiohttp_request)

        extracted_google_session_token_protocol = (
            ExtractedGoogleSessionTokenProtocol(
                google_session_token=str(uuid.uuid4())
                if test_case != 'has_no_token_provided'
                else None
            )
        )
        store.input(extracted_google_session_token_protocol)
        assert not store.is_active()

        extracted_places_autocomplete_protocol = (
            ExtractedPlacesAutocompleteProtocol(
                autocomplete_request=autocomplete_request,
                language=LocaleType.NL,
            )
        )
        store.input(extracted_places_autocomplete_protocol)
        assert store.is_active()

        # disable env mocks
        settings.MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE = False

        monkeypatch.setattr(
            Client,
            'places_autocomplete',
            lambda *args, **kwargs: MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST,
        )

        result = await store.output()
        assert isinstance(result, SuggestedPlacesProtocol)
        assert result.status == PlacesStatusType.OK
        assert result.suggested_places == MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST

        # check the cache has cached geocode data
        assert await cache.get(cache_key)
