"""
backend.tests.tag.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.tag.extractors.extracted_tag_ids import ExtractedTagIds
from backend.apps.tag.extractors.protocols import (
    ExtractedTagIdsProtocol,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedTagIds:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        tag_ids = []

        if test_case == 'tag_ids_in_request':
            tag_ids.append(1)
            req['tag_ids'] = tag_ids

        context = {}
        if test_case == 'tag_ids_in_context':
            tag_ids.append(1)
            context['tag_ids'] = tag_ids

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'tag_ids_in_request',
            'tag_ids_in_context',
            'no_tag_ids_provided',
        ],
    )
    async def test_extracted_tag_ids(self, test_case):
        extractor = ExtractedTagIds()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedTagIdsProtocol)
        assert bool(result.tag_ids) == (test_case != 'no_tag_ids_provided')
