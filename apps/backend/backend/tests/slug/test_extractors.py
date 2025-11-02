"""
backend.tests.slug.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request

from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.slug.extractors.extracted_slug_levels import (
    ExtractedSlugLevels,
)
from backend.apps.slug.extractors.extracted_slug_levels_ import (
    ExtractedSlugLevels_,
)
from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol
from backend.utils.graphql_request_context import GraphQLRequestContext

RAW_SLUG = {'slug': 'wnRxb1aw/garden-cafe/#101'}


@pytest.mark.asyncio
class TestExtractedSlugLevels:
    @staticmethod
    def _get_intro_protocol():
        def json_():
            return RAW_SLUG

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @staticmethod
    def _get_graph_intro_protocol():
        req = make_mocked_request('POST', '/')
        req.slug = RAW_SLUG
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    async def test_extracted_slug_levels_(self):
        extracted_slug_levels = ExtractedSlugLevels_()

        intro_protocol = self._get_intro_protocol()
        extracted_slug_levels.input(intro_protocol)
        result = await extracted_slug_levels.output()

        assert isinstance(result, ExtractedSlugLevelsProtocol)
        assert result.slug_fields

    async def test_extracted_slug_levels(self):
        extracted_slug_levels = ExtractedSlugLevels()

        graph_intro_protocol = self._get_graph_intro_protocol()
        extracted_slug_levels.input(graph_intro_protocol)
        result = await extracted_slug_levels.output()

        assert isinstance(result, ExtractedSlugLevelsProtocol)
        assert result.slug_fields
