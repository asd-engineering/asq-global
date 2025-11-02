"""
backend.tests.venue.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import (
    IntroProtocol,
    GraphIntroProtocol,
)
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.apps.venue.extractors.extracted_venue_fields import (
    ExtractedVenueCreationFields,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue.extractors.extracted_venue_fields import (
    ExtractedVenueUpdatingFields,
)
from backend.apps.venue.extractors.protocols import (
    ExtractedVenueIdProtocol,
    ExtractedVenueUpdatingFieldsProtocol,
    ExtractedVenueCreationFieldsProtocol,
)
from backend.apps.venue.types import VenueType
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


VENUE_JSON_DATA = {
    'venue_name': 'Huge palace with stuuning view at sightseeing location',
    'venue_description': 'Description for new Venue',
    'place_id': 'ChIJwwlNLKapyEcRYc1nvZUEMh4',
    'working_time': [
        {'week_day': 1, 'open_time': 540, 'close_time': 1290},
        {'week_day': 2, 'open_time': 570, 'close_time': 1260},
    ],
    'contact_name': 'Contact_name_here',
    'contact_phone': '+380 97 402 75 36',
    'contact_email': 'email@none.none.net',
    'allow_customer_catering': False,
    'label_id': 1,
    'venue_type': VenueType.SOCIAL.value,
}


@pytest.mark.asyncio
class TestExtractedVenueId:
    @staticmethod
    def _venue_fields_post_rest_intro_protocol():
        def json_():
            fields = VENUE_JSON_DATA.copy()
            fields.update({'venue_id': 1})
            return fields

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @staticmethod
    def _venue_fields_get_rest_intro_protocol():
        req = make_mocked_request('GET', '/', match_info={'venue_id': 1})
        return IntroProtocol(request=req)

    @staticmethod
    def _venue_fields_graph_intro_protocol():
        req = make_mocked_request('POST', '/')
        fields = VENUE_JSON_DATA.copy()
        fields['venue_id'] = 1
        req['input'] = fields
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'extractor_class,protocol_func',
        [
            # REST GET Intro protocol
            (ExtractedVenueId_, '_venue_fields_get_rest_intro_protocol'),
            # REST POST Intro protocol
            (ExtractedVenueId_, '_venue_fields_post_rest_intro_protocol'),
            # GraphQL Intro Protocol
            (ExtractedVenueId, '_venue_fields_graph_intro_protocol'),
        ],
    )
    async def test_extracted_venue_id(self, extractor_class, protocol_func):
        extracted = extractor_class()

        intro_protocol = getattr(self, protocol_func)()
        extracted.input(intro_protocol)

        result = await extracted.output()
        assert isinstance(result, ExtractedVenueIdProtocol)
        assert hasattr(result, 'venue_id')
        assert result.venue_id


@pytest.mark.asyncio
class TestExtractedVenueCreationFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        request_fields = VENUE_JSON_DATA.copy()

        if test_case == 'no_working_time':
            request_fields.pop('working_time')
        elif test_case == 'all_day_working_time':
            request_fields['working_time'][0]['open_time'] = 0
            request_fields['working_time'][0]['close_time'] = 1440
        elif test_case == 'contact_name_too_long':
            request_fields['contact_name'] = (
                'a' * 41
            )  # more than 40 characters
        elif test_case == 'description_too_long':
            request_fields['venue_description'] = (
                'a' * 3001
            )  # more than 3000 characters
        elif test_case == 'rules_too_long':
            request_fields['venue_rules'] = 'a' * 3001
        elif test_case == 'venue_type_not_set':
            request_fields.pop('venue_type')

        def _json():
            return request_fields

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(_json())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                'happy_path',
                not_raises(Exception),
            ),
            (
                'all_day_working_time',
                not_raises(Exception),
            ),
            (
                'no_working_time',
                pytest.raises(ValidationError),
            ),
            (
                'contact_name_too_long',
                pytest.raises(ValidationError),
            ),
            (
                'description_too_long',
                pytest.raises(ValidationError),
            ),
            (
                'rules_too_long',
                pytest.raises(ValidationError),
            ),
            (
                'venue_type_not_set',
                not_raises(Exception),
            ),
        ],
    )
    async def test_extracted_venue_fields(self, test_case, expected_error):
        extractor = ExtractedVenueCreationFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedVenueCreationFieldsProtocol)
            assert result.venue_fields

            # check the working time is set
            assert result.venue_fields.working_time

            assert (
                result.venue_fields.venue_type == VenueType.BUSINESS.value
                if test_case == 'venue_type_not_set'
                else VenueType.SOCIAL.value
            )


@pytest.mark.asyncio
class TestExtractedVenueUpdatingFields:
    @staticmethod
    def _get_intro_protocol():
        def _json():
            data = VENUE_JSON_DATA.copy()
            data.pop('venue_type')
            return data

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(_json())
        return IntroProtocol(request=req)

    async def test_extracted_venue_update_fields(self):
        extracted_venue_fields = ExtractedVenueUpdatingFields()

        intro_protocol = self._get_intro_protocol()
        extracted_venue_fields.input(intro_protocol)
        assert extracted_venue_fields.is_active()

        result = await extracted_venue_fields.output()
        assert isinstance(result, ExtractedVenueUpdatingFieldsProtocol)
        assert result.venue_fields
        assert not result.venue_fields.venue_type
