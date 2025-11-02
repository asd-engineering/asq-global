"""
backend.tests.label.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro

from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.label.extractors.extracted_label_id import ExtractedLabelId
from backend.apps.label.extractors.extracted_label_id_ import ExtractedLabelId_
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_rest_intro_protocol():
        def json_():
            return {'label_id': 1}

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @staticmethod
    def _get_fake_rest_intro_protocol():
        req = make_mocked_request('GET', '/')
        return IntroProtocol(request=req)

    @staticmethod
    def _get_graph_intro_protocol():
        req = make_mocked_request('POST', '/')
        req['input'] = {'label_id': 1}
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'extractor_class,protocol_func,expected_output_class,expected_error',
        [
            # Test the old REST extractor
            (
                ExtractedLabelId_,
                '_get_rest_intro_protocol',
                ExtractedLabelIdProtocol,
                not_raises(JsonBadRequest),
            ),
            # Test the old REST extractor with wrong method - expect error
            (
                ExtractedLabelId_,
                '_get_fake_rest_intro_protocol',
                ExtractedLabelIdProtocol,
                pytest.raises(JsonBadRequest),
            ),
            # Test the new GraphQL extractor
            (
                ExtractedLabelId,
                '_get_graph_intro_protocol',
                ExtractedLabelIdProtocol,
                not_raises(JsonBadRequest),
            ),
        ],
    )
    async def test_extracted_rest_label_id(
        self,
        extractor_class,
        protocol_func,
        expected_output_class,
        expected_error,
    ):
        extracted_label_id = extractor_class()

        intro_protocol = getattr(self, protocol_func)()
        extracted_label_id.input(intro_protocol)
        assert extracted_label_id.is_active()

        with expected_error:
            result = await extracted_label_id.output()
            assert isinstance(result, expected_output_class)
            assert result.label_id
