"""
backend.tests.venue_tag.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.venue_tag.extractors.extracted_tag_fields import (
    ExtractedTagFields,
)
from backend.apps.venue_tag.extractors.extracted_venue_tag import (
    ExtractedVenueTag,
)
from backend.apps.venue_tag.extractors.protocols import (
    ExtractedVenueTagProtocol,
    ExtractedTagFieldsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


VENUE_TAG_NAME = 'test tag'


@pytest.mark.asyncio
class TestExtractedVenueTag:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'tag_in_request':
            req['tag'] = VENUE_TAG_NAME

        context = {}
        if test_case == 'tag_in_context':
            context['tag'] = VENUE_TAG_NAME

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'tag_in_request',
            'tag_in_context',
            'no_tag_provided',
        ],
    )
    async def test_extracted_venue_tag(self, test_case):
        extractor = ExtractedVenueTag()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedVenueTagProtocol)
        assert bool(result.venue_tag) == (test_case != 'no_tag_provided')


@pytest.mark.asyncio
class TestExtractedTagFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'tag_fields_in_request':
            req['tag_name_nl'] = 'test'
            req['tag_name_en'] = 'test'
            req['tag_importance'] = 1
        elif test_case == 'code_injection':
            req['tag_name_nl'] = '<script>alert("test")</script>'
            req['tag_name_en'] = 'test'
            req['tag_importance'] = 1

        context = {}
        if test_case == 'tag_fields_in_context':
            context['tag_name_nl'] = 'test'
            context['tag_name_en'] = 'test'
            context['tag_importance'] = 1
        elif test_case == 'tag_name_too_long':
            context['tag_name_nl'] = 'a' * 100
            context['tag_name_en'] = 'a' * 100
            context['tag_importance'] = 1

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('tag_fields_in_request', not_raises(Exception)),
            ('tag_fields_in_context', not_raises(Exception)),
            ('tag_name_too_long', pytest.raises(ValidationError)),
            ('code_injection', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_tag_fields(self, test_case, expected_error):
        extractor = ExtractedTagFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedTagFieldsProtocol)
            assert bool(result.tag_fields.tag_name_nl) == (
                test_case
                in (
                    'tag_fields_in_request',
                    'tag_fields_in_context',
                )
            )
            assert bool(result.tag_fields.tag_name_en) == (
                test_case
                in (
                    'tag_fields_in_request',
                    'tag_fields_in_context',
                )
            )
            assert bool(result.tag_fields.tag_importance) == (
                test_case
                in (
                    'tag_fields_in_request',
                    'tag_fields_in_context',
                )
            )
