"""
backend.tests.geo.test_extractors
"""

import uuid

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.account.types import LocaleType
from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.geo.extractors.extracted_address import (
    ExtractedPlacesAddress,
)
from backend.apps.geo.extractors.extracted_geo_id import ExtractedGeoId
from backend.apps.geo.extractors.extracted_geo_id_ import ExtractedGeoId_
from backend.apps.geo.extractors.extracted_google_session_token import (
    ExtractedGoogleSessionToken,
    ExtractedGoogleSessionToken_,
)
from backend.apps.geo.extractors.extracted_location import ExtractedLocation
from backend.apps.geo.extractors.extracted_places_autocomplete_request import (
    ExtractedPlacesAutocompleteRequest,
)
from backend.apps.geo.extractors.protocols import (
    ExtractedGeoIdProtocol,
    ExtractedPlacesAddressProtocol,
    ExtractedPlacesAutocompleteProtocol,
    ExtractedLocationProtocol,
    ExtractedGoogleSessionTokenProtocol,
)
from backend.apps.geo.extractors.extracted_places_ids import (
    ExtractedPlacesIds,
    ExtractedPlaceId,
)
from backend.apps.geo.extractors.protocols import ExtractedPlacesIdsProtocol
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _geo_rest_intro_protocol(has_organisation_geo):
        req = make_mocked_request('GET', '/', match_info={'geo_id': 1})
        return IntroProtocol(request=req)

    @staticmethod
    def _geo_graph_intro_protocol(has_organisation_geo):
        req = make_mocked_request('POST', '/')

        context = {'geo_id': 1}
        if has_organisation_geo:
            context = {}
            req['coc_geo_id'] = 1
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @staticmethod
    def _get_place_id_intro_protocol():
        req = make_mocked_request(
            'GET', '/', match_info={'place_id': 'ChIJzYl76bAoxEcR93AtKcItP-s'}
        )
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'extractor_class,protocol_func,has_organisation_geo',
        [
            # REST GET Intro protocol
            (ExtractedGeoId_, '_geo_rest_intro_protocol', False),
            # GraphQL Intro Protocol
            (ExtractedGeoId, '_geo_graph_intro_protocol', False),
            # GraphQL Intro Protocol with only organisation KvK geo
            (ExtractedGeoId, '_geo_graph_intro_protocol', True),
        ],
    )
    async def test_extracted_geo_id(
        self, extractor_class, protocol_func, has_organisation_geo
    ):
        extracted_geo_id = extractor_class()

        intro_protocol = getattr(self, protocol_func)(has_organisation_geo)
        extracted_geo_id.input(intro_protocol)
        assert extracted_geo_id.is_active()

        result = await extracted_geo_id.output()
        assert isinstance(result, ExtractedGeoIdProtocol)
        assert hasattr(result, 'geo_id')
        assert result.geo_id

    async def test_output_success(self):
        extracted_places_ids = ExtractedPlacesIds()

        extracted_places_ids.input(self._get_place_id_intro_protocol())
        result = await extracted_places_ids.output()
        assert isinstance(result, ExtractedPlacesIdsProtocol)
        assert hasattr(result, 'place_id')
        assert hasattr(result, 'finance_place_id')


@pytest.mark.asyncio
class TestExtractedPlacesAddress:
    @staticmethod
    def _geo_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'has_address_in_request':
            req[
                'address'
            ] = 'Nieuwe Keizersgracht 1A, 1018 DR Amsterdam, Netherlands'
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_address_in_request', not_raises(Exception)),
            ('has_no_address_in_request', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_places_address(self, test_case, expected_error):
        extractor = ExtractedPlacesAddress()

        graph_intro_protocol = self._geo_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedPlacesAddressProtocol)
            assert result.address


@pytest.mark.asyncio
class TestExtractedPlacesAutocompleteRequest:
    @staticmethod
    def _geo_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'has_autocomplete_request':
            req['autocomplete_request'] = 'Amsterdam, Netherlands'
            req['language'] = 'en'
        elif test_case == 'has_no_language_provided':
            req['autocomplete_request'] = 'Amsterdam, Netherlands'
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_autocomplete_request', not_raises(Exception)),
            ('has_no_language_provided', not_raises(Exception)),
            ('has_no_autocomplete_request', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_places_autocomplete_request(
        self, test_case, expected_error
    ):
        extractor = ExtractedPlacesAutocompleteRequest()

        graph_intro_protocol = self._geo_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedPlacesAutocompleteProtocol)
            assert result.autocomplete_request
            assert (
                result.language == LocaleType.EN.value
                if test_case == 'has_autocomplete_request'
                else LocaleType.NL.value
            )


@pytest.mark.asyncio
class TestExtractedPlaceId:
    @staticmethod
    def _geo_graph_intro_protocol(has_place_id_in_request):
        req = make_mocked_request('POST', '/')

        if has_place_id_in_request:
            req['place_id'] = 'ChIJm9tMy5cJxkcRTvmesU7WPaM'
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'has_place_id_in_request',
        [True, False],
    )
    async def test_extracted_place_id(self, has_place_id_in_request):
        extractor = ExtractedPlaceId()

        graph_intro_protocol = self._geo_graph_intro_protocol(
            has_place_id_in_request
        )
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedPlacesIdsProtocol)
        assert bool(result.place_id) == has_place_id_in_request
        assert not result.finance_place_id


@pytest.mark.asyncio
class TestExtractedLocation:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}
        location = {
            'longitude': 4.90940829,
            'latitude': 52.3559077,  # Amsterdam
        }

        req['location'] = location

        if test_case == 'location_in_request_context':
            req.pop('location')
            context['location'] = location
        elif test_case == 'location_in_input':
            req.pop('location')
            req['input'] = {'location': location}
        elif test_case == 'no_location_provided':
            req['location'] = None
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('location_in_request', not_raises(Exception)),
            ('location_in_request_context', not_raises(Exception)),
            ('location_in_input', not_raises(Exception)),
            ('no_location_provided', not_raises(Exception)),
        ],
    )
    async def test_extracted_location(self, test_case, expected_error):
        extractor = ExtractedLocation()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedLocationProtocol)
            assert bool(result.location) == (
                test_case != 'no_location_provided'
            )


@pytest.mark.asyncio
class TestExtractedGoogleSessionToken:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        context = {}

        if test_case == 'token_in_query_parameters':
            req['google_session_token'] = str(uuid.uuid4())
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'token_in_query_parameters',
            'no_token_in_query_parameters',
        ],
    )
    async def test_extracted_google_session_token(self, test_case):
        extractor = ExtractedGoogleSessionToken()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedGoogleSessionTokenProtocol)
        assert bool(result.google_session_token) == (
            test_case != 'no_token_in_query_parameters'
        )


@pytest.mark.asyncio
class TestExtractedGoogleSessionToken_:
    @staticmethod
    def _get_intro_protocol(test_case):
        protocol = None
        token = str(uuid.uuid4())

        def json_():
            return {'google_session_token': token}

        if test_case == 'get_method':
            req = make_mocked_request(
                'GET', '/', match_info={'google_session_token': token}
            )
            protocol = IntroProtocol(request=req)
        elif test_case in (
            'post_method',
            'post_method_but_no_fields',
            'patch_method',
        ):
            method = 'PATCH' if test_case == 'patch_method' else 'POST'
            req = make_mocked_request(method, '/')

            if test_case != 'post_method_but_no_fields':
                req.json = make_mocked_coro(json_())
            protocol = IntroProtocol(request=req)
        return protocol

    @pytest.mark.parametrize(
        'test_case',
        [
            'post_method',
            'get_method',
            'post_method_but_no_fields',
            'patch_method',
        ],
    )
    async def test_extracted_google_session_token(self, test_case):
        extractor = ExtractedGoogleSessionToken_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedGoogleSessionTokenProtocol)
        assert bool(result.google_session_token) == (
            test_case in ('post_method', 'get_method', 'patch_method')
        )
