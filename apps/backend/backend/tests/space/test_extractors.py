"""
backend.tests.space.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.space.extractors.extracted_space_fields import (
    ExtractedSpaceFields,
)
from backend.apps.space.extractors.extracted_space_seo_details import (
    ExtractedSpaceSeoDetails,
)
from backend.apps.space.extractors.extracted_space_slugs import (
    ExtractedSpaceSlugs,
)
from backend.apps.space.extractors.extracted_venue_spaces_request import (
    ExtractedVenueSpacesRequest,
)
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceFieldsProtocol,
    ExtractedSpaceSlugsProtocol,
    ExtractedSpaceUpdateFieldsProtocol,
    ExtractedVenueSpacesRequestProtocol,
    ExtractedSpaceSeoProtocol,
)
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.extractors.extracted_space_ids import ExtractedSpaceIds
from backend.apps.space.extractors.protocols import ExtractedSpaceIdsProtocol
from backend.apps.space.extractors.extracted_spaces_availability_fields import (
    ExtractedSpacesAvailabilityFields,
)
from backend.apps.space.extractors.protocols import (
    ExtractedSpaceIdProtocol,
    ExtractedSpacesAvailabilityFieldsProtocol,
)
from backend.apps.space.extractors.extracted_space_fields_ import (
    ExtractedSpaceFields_,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


RAW_SPACE_DATA = {
    'venue_id': 60,
    'internal_name': 'Name',
    'space_description': 'Custom space description',
    'access_instructions': 'On the corner near shopping mall',
    'booking_limit': 100,
    'space_size': 30,
    'has_discount': True,
    'discount_percentage': None,
    'discount_description': None,
    'wifi_name': 'WIFI',
    'wifi_code': None,
    'space_booking_type': 'MANUAL',
    'cancellation_th': None,
    'book_before_min_th': 30,
    'host_approval_th': None,
    'short_day_price': 10.0,
    'half_day_price': 15.0,
    'day_price': 20.0,
    'full_day_price': 25.0,
    'service_break': 30,
    'preparation_time': 30,
    'label_id': 1,
    'categories': [{'category_id': 1, 'has_mandatory': False}],
}


@pytest.mark.asyncio
class TestExtractedSpaceFields_:
    @staticmethod
    def _get_intro_protocol(test_case):
        protocol = None

        def json_():
            fields = RAW_SPACE_DATA.copy()
            fields.update({'space_id': 1})

            if test_case == 'space_description_over_1000':
                long_description = '1' * 1001
                fields.update({'space_description': long_description})
            return fields

        if test_case == 'get_method':
            req = make_mocked_request('GET', '/', match_info={'space_id': 1})
            protocol = IntroProtocol(request=req)
        elif test_case in (
            'post_method',
            'post_method_but_no_fields',
            'patch_method',
            'space_description_over_1000',
        ):
            method = 'PATCH' if test_case == 'patch_method' else 'POST'
            req = make_mocked_request(method, '/')

            if test_case != 'post_method_but_no_fields':
                req.json = make_mocked_coro(json_())
            protocol = IntroProtocol(request=req)
        return protocol

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('post_method', not_raises(Exception)),
            ('get_method', pytest.raises(JsonBadRequest)),
            ('post_method_but_no_fields', pytest.raises(JsonBadRequest)),
            ('patch_method', not_raises(Exception)),
            ('space_description_over_1000', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_space_fields(self, test_case, expected_error):
        extractor = ExtractedSpaceFields_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            if test_case != 'patch_method':
                assert isinstance(result, ExtractedSpaceFieldsProtocol)
            else:
                assert isinstance(result, ExtractedSpaceUpdateFieldsProtocol)
            assert hasattr(result, 'space_fields')
            assert result.space_fields


@pytest.mark.asyncio
class TestExtractedSpaceFields:
    @staticmethod
    def _get_intro_protocol(in_request, in_context, in_input):
        req = make_mocked_request('POST', '/')
        req['input'] = RAW_SPACE_DATA
        context = {}
        space_ids = [1, 2, 3]

        if in_request:
            req['space_ids'] = space_ids

        if in_context:
            context['space_id'] = space_ids

        if in_input:
            req['input']['space_id'] = space_ids
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'in_request,in_context,in_input',
        [
            (True, False, False),
            (False, True, False),
            (False, False, True),
        ],
    )
    async def test_extracted_space_fields(
        self, in_request, in_context, in_input
    ):
        extractor = ExtractedSpaceFields()

        intro_protocol = self._get_intro_protocol(
            in_request, in_context, in_input
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()

        assert isinstance(result, ExtractedSpaceFieldsProtocol)
        assert hasattr(result, 'space_fields')
        assert result.space_fields


@pytest.mark.asyncio
class TestExtractedSpaceIds:
    @staticmethod
    def _get_intro_protocol(in_request, in_context):
        req = make_mocked_request('POST', '/')
        context = {}

        if in_request:
            req['space_ids'] = [1, 2, 3]

        if in_context:
            context['space_ids'] = [1, 2, 3]
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'in_request,in_context', [(True, False), (False, True)]
    )
    async def test_extracted_space_ids(self, in_request, in_context):
        extractor = ExtractedSpaceIds()

        intro_protocol = self._get_intro_protocol(in_request, in_context)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedSpaceIdsProtocol)
        assert hasattr(result, 'space_ids')
        assert result.space_ids


@pytest.mark.asyncio
class TestExtractedSpaceId_:
    @staticmethod
    def _get_intro_protocol(test_case):
        protocol = None

        def json_():
            fields = RAW_SPACE_DATA.copy()
            fields.update({'space_id': 1})
            return fields

        if test_case == 'get_method':
            req = make_mocked_request('GET', '/', match_info={'space_id': 1})
            protocol = IntroProtocol(request=req)
        elif test_case == 'post_method':
            req = make_mocked_request('POST', '/')
            req.json = make_mocked_coro(json_())
            protocol = IntroProtocol(request=req)
        return protocol

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('get_method', not_raises(Exception)),
            ('post_method', not_raises(Exception)),
        ],
    )
    async def test_extracted_space_id(self, test_case, expected_error):
        extractor = ExtractedSpaceId_()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSpaceIdProtocol)
            assert hasattr(result, 'space_id')
            assert result.space_id


@pytest.mark.asyncio
class TestExtractedSpaceId:
    @staticmethod
    def _get_intro_protocol(in_request, in_context, in_input):
        req = make_mocked_request('POST', '/')
        req['input'] = RAW_SPACE_DATA
        context = {}

        if in_request:
            req['space_id'] = 1

        if in_context:
            context['space_id'] = 1

        if in_input:
            req['input']['space_id'] = 1
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'in_request,in_context,in_input',
        [
            (True, False, False),
            (False, True, False),
            (False, False, True),
        ],
    )
    async def test_extracted_space_id(self, in_request, in_context, in_input):
        extractor = ExtractedSpaceId()

        intro_protocol = self._get_intro_protocol(
            in_request, in_context, in_input
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedSpaceIdProtocol)
        assert hasattr(result, 'space_id')
        assert result.space_id


@pytest.mark.asyncio
class TestExtractedSpaceSlugs:
    @staticmethod
    def _get_extracted_space_slugs_protocol():
        req = make_mocked_request('POST', '/')
        req['space_slugs'] = [
            '/pW6yKcAC/dierense-toren/101',
            '/dzIyhity/nh-conference-centre-leeuwenhorst/101',
            '/s5QM6d5O/bilderberg-hotel-de-buunderkamp/101',
        ]

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    async def test_extracted_space_slugs(self):
        extractor = ExtractedSpaceSlugs()

        intro_protocol = self._get_extracted_space_slugs_protocol()
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedSpaceSlugsProtocol)
        assert len(result.space_slugs) == 3


@pytest.mark.asyncio
class TestExtractedSpacesAvailabilityFields:
    @staticmethod
    def _spaces_availability_fields_graph_intro_protocol(fields):
        req = make_mocked_request('POST', '/')
        req['input'] = fields
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'fields,expected_error',
        [
            # GraphQL Intro Protocol with valid fields (without closing reason)
            (
                {
                    'spaces_ids': [1, 2],
                    'slot_from': '2020-05-16 10:00',
                    'slot_to': '2020-05-16 15:00',
                    'is_opened': True,
                },
                not_raises(Exception),
            ),
            # GraphQL Intro Protocol with valid fields (with closing reason)
            (
                {
                    'spaces_ids': [1, 2],
                    'slot_from': '2020-05-16 10:00',
                    'slot_to': '2020-05-16 15:00',
                    'is_opened': True,
                    'reason': 'test',
                },
                not_raises(Exception),
            ),
            # GraphQL Intro Protocol with invalid fields -- not valid list
            (
                {
                    'spaces_ids': 1,
                    'slot_from': '2020-05-16 10:00',
                    'slot_to': '2020-05-16 15:00',
                    'is_opened': True,
                },
                pytest.raises(JsonBadRequest),
            ),
            # GraphQL Intro Protocol with invalid fields -- missing field
            (
                {
                    'spaces_ids': [1, 2],
                    'slot_from': '2020-05-16 10:00',
                    'slot_to': '2020-05-16 14:00',
                },
                pytest.raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_space_id(self, fields, expected_error):
        extracted = ExtractedSpacesAvailabilityFields()

        intro_protocol = self._spaces_availability_fields_graph_intro_protocol(
            fields
        )
        extracted.input(intro_protocol)
        assert extracted.is_active()

        with expected_error:
            result = await extracted.output()
            assert isinstance(
                result, ExtractedSpacesAvailabilityFieldsProtocol
            )
            assert result.availability_fields

            if fields.get('reason'):
                assert result.availability_fields.reason


@pytest.mark.asyncio
class TestExtractedVenueSpacesRequest:
    @staticmethod
    def _spaces_availability_fields_graph_intro_protocol(
        show_all_spaces_provided,
    ):
        req = make_mocked_request('POST', '/')
        req['venue_id'] = 1

        if show_all_spaces_provided:
            req['show_all_spaces'] = show_all_spaces_provided
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize('show_all_spaces_provided', [True, False])
    async def test_extracted_venue_spaces_request(
        self, show_all_spaces_provided
    ):
        extractor = ExtractedVenueSpacesRequest()

        intro_protocol = self._spaces_availability_fields_graph_intro_protocol(
            show_all_spaces_provided
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedVenueSpacesRequestProtocol)
        assert result.venue_id
        assert bool(result.show_all_spaces) == show_all_spaces_provided


@pytest.mark.asyncio
class TestExtractedSpaceSeoDetails:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req_input = {
            'space_id': 1,
            'h2': '1',
            'h1': '2',
            'description': None,
        }
        req['input'] = req_input

        if test_case == 'space_id_is_missing':
            req_input.pop('space_id')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('space_id_is_missing', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_space_seo_details(
        self, test_case, expected_error
    ):
        extractor = ExtractedSpaceSeoDetails()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSpaceSeoProtocol)
            assert result.seo
