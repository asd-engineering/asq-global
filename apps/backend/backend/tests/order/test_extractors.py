"""
backend.tests.order.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.order.extractors.extracted_order_id import ExtractedOrderId
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_graph_intro_protocol():
        req = make_mocked_request('POST', '/')
        req['order_id'] = 1
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    async def test_extracted_order_id(self):
        extractor = ExtractedOrderId()

        intro_protocol = self._get_graph_intro_protocol()
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedOrderIdProtocol)
        assert hasattr(result, 'order_id')
        assert result.order_id
