"""
backend.tests.blog.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.blog.extractors.extracted_blog_article_slug import (
    ExtractedBlogArticleSlug,
)
from backend.apps.blog.extractors.extracted_preview import ExtractedCMSPreview
from backend.apps.blog.extractors.protocols import (
    ExtractedBlogArticleSlugProtocol,
    ExtractedCMSPreviewProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedBlogArticleSlug:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['article_slug'] = (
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
    async def test_extracted_blog_article_slug(
        self, test_case, expected_error
    ):
        extractor = ExtractedBlogArticleSlug()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedBlogArticleSlugProtocol)
            assert result.slug


@pytest.mark.asyncio
class TestExtractedCMSPreview:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        if test_case == 'has_preview':
            req['preview'] = True
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_preview',
            'has_no_preview',
        ],
    )
    async def test_extracted_cms_preview(
        self,
        test_case,
    ):
        extractor = ExtractedCMSPreview()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedCMSPreviewProtocol)
        assert bool(result.preview) == (test_case == 'has_preview')
