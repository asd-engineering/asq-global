"""
backend.tests.geo.test_resolvers
"""

import uuid

import pytest
from googlemaps import Client

from backend.apps.account.types import LocaleType
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.apps.geo.types import PlacesStatusType
from backend.utils.requests_mocks import (
    MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
    MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST,
)


@pytest.mark.asyncio
class TestGetGeocodeResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/geo/queries/get_geocode.gql'

    async def test_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        monkeypatch,
    ):
        # set request account
        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            Client,
            'geocode',
            lambda *args, **kwargs: [
                MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result']
            ],
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'address': 'Amsterdam'},
            context=ttftt_engine_context,
        )
        assert len(result['data']['get_geocode']) == 1
        geocode = result['data']['get_geocode'][0]
        assert (
            geocode['place_id']
            == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result']['place_id']
        )
        assert (
            geocode['formatted_address']
            == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                'formatted_address'
            ]
        )


@pytest.mark.asyncio
class TestGetPlaceInfoResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/geo/queries/get_place_info.gql'

    @pytest.mark.parametrize(
        'has_session_token',
        [True, False],
    )
    async def test_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        monkeypatch,
        has_session_token,
    ):
        # set request account
        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            Client,
            'place',
            lambda *args, **kwargs: MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'place_id': MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                    'place_id'
                ],
                'google_session_token': str(uuid.uuid4())
                if has_session_token
                else None,
            },
            context=ttftt_engine_context,
        )
        assert result['data']['get_place_info']
        assert (
            result['data']['get_place_info']['result']['place_id']
            == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result']['place_id']
        )
        assert (
            result['data']['get_place_info']['result']['formatted_address']
            == MOCKED_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE['result'][
                'formatted_address'
            ]
        )


@pytest.mark.asyncio
class TestPlacesAutocompleteResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/geo/queries/places_autocomplete.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_session_token',
            'has_no_session_token',
            'has_no_language',
        ],
    )
    async def test_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        monkeypatch,
        test_case,
    ):
        # set request account
        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            Client,
            'places_autocomplete',
            lambda *args, **kwargs: MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'autocomplete_request': 'Amsterdam',
                'google_session_token': str(uuid.uuid4())
                if test_case == 'has_session_token'
                else '',
                'language': LocaleType.EN.value.lower()
                if test_case != 'has_no_language'
                else '',
            },
            context=ttftt_engine_context,
        )
        assert result['data']['places_autocomplete']
        assert (
            result['data']['places_autocomplete']['status']
            == PlacesStatusType.OK.value
        )
        assert (
            result['data']['places_autocomplete']['predictions'][-1][
                'place_id'
            ]
            == MOCKED_GOOGLE_AUTOCOMPLETE_REQUEST[-1]['place_id']
        )
