"""
backend.tests.space_top.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space_top.extractors.extracted_space_top_update_fields import (
    ExtractedSpaceTopUpdateFields,
)
from backend.apps.space_top.extractors.protocols import (
    ExtractedSpaceTopUpdateFieldsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedSpaceTopUpdateFields:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = [
            {'space_id': 1, 'rank': 1},
            {'space_id': 2, 'rank': 2},
        ]

        if test_case == 'no_rank_provided':
            req['input'][0]['rank'] = None

        context = {}

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_fields', not_raises(Exception)),
            ('no_rank_provided', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_space_top_update_fields(
        self, test_case, expected_error
    ):
        extractor = ExtractedSpaceTopUpdateFields()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedSpaceTopUpdateFieldsProtocol)
            assert result.update_fields
