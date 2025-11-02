"""
backend.tests.helpdesk.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.helpdesk.extractors.extracted_faq_category_slug import (
    ExtractedFAQCategorySlug,
)
from backend.apps.helpdesk.extractors.extracted_faq_story_slug import (
    ExtractedFAQStorySlug,
)
from backend.apps.helpdesk.extractors.extracted_search_term import (
    ExtractedSearchTerm,
)
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedFAQCategorySlugProtocol,
    ExtractedFAQStorySlugProtocol,
    ExtractedSearchTermProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedFAQCategorySlug:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['category_slug'] = (
            'some-slug' if test_case == 'happy_path' else None
        )
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('missing_slug', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_faq_category_slug(
        self, test_case, expected_error
    ):
        extractor = ExtractedFAQCategorySlug()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedFAQCategorySlugProtocol)
            assert result.slug


@pytest.mark.asyncio
class TestExtractedFAQStorySlug:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['story_slug'] = 'some-slug' if test_case == 'happy_path' else None
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('missing_slug', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_faq_story_slug(self, test_case, expected_error):
        extractor = ExtractedFAQStorySlug()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedFAQStorySlugProtocol)
            assert result.slug


@pytest.mark.asyncio
class TestExtractedSearchTerm:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['search_term'] = (
            'how to find a space' if test_case == 'happy_path' else None
        )
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('missing_search_term', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_search_term(self, test_case, expected_error):
        extractor = ExtractedSearchTerm()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSearchTermProtocol)
            assert result.search_term
