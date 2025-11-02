"""
backend.tests.collection.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.collection.extractors.extracted_collection_fields import (
    ExtractedCollectionFields,
)
from backend.apps.collection.extractors.extracted_collection_id import (
    ExtractedCollectionId,
)
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
    ExtractedCollectionIdProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedCollectionFields:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')
        req['input'] = {
            'image_id': 1 if test_case != 'missing_image_id' else None,
            'collection_id': 1
            if test_case != 'missing_collection_id'
            else None,
            'has_public_page': True,
        }
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('all_valid', not_raises(Exception)),
            ('missing_image_id', pytest.raises(ValidationError)),
            ('missing_collection_id', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_collection_fields(
        self, test_case, expected_error
    ):
        extractor = ExtractedCollectionFields()

        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCollectionFieldsProtocol)
            assert result.collection_fields.collection_id
            assert result.collection_fields.image_id


@pytest.mark.asyncio
class TestExtractedCollectionId:
    @staticmethod
    def _get_intro_protocol(in_request, in_context, in_input):
        req = make_mocked_request('POST', '/')
        req['input'] = {}
        context = {}

        if in_request:
            req['collection_id'] = 1

        if in_context:
            context['collection_id'] = 1

        if in_input:
            req['input']['collection_id'] = 1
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
    async def test_extracted_collection_id(
        self, in_request, in_context, in_input
    ):
        extractor = ExtractedCollectionId()

        intro_protocol = self._get_intro_protocol(
            in_request, in_context, in_input
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedCollectionIdProtocol)
        assert result.collection_id
