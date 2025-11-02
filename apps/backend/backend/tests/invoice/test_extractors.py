"""
backend.tests.invoice.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.invoice.extractors.extracted_invoice_id import (
    ExtractedInvoiceId,
)
from backend.apps.invoice.extractors.protocols import (
    ExtractedInvoiceIdProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext

INVOICE_ID = '2020-11/312'


@pytest.mark.asyncio
class TestExtractedInvoiceId:
    @staticmethod
    def _get_graph_intro_protocol(is_context, is_input):
        req = make_mocked_request('POST', '/')
        if is_context:
            return GraphIntroProtocol(
                request=req,
                context=GraphQLRequestContext({'invoice_id': INVOICE_ID}),
            )

        if is_input:
            req['input'] = {'invoice_id': INVOICE_ID}
            return GraphIntroProtocol(
                request=req, context=GraphQLRequestContext({})
            )

        req['invoice_id'] = INVOICE_ID
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'intro,is_context,is_input,expected_error',
        [
            # Valid ID in request
            (
                '_get_graph_intro_protocol',
                False,
                False,
                not_raises(Exception),
            ),
            # Valid ID in context
            (
                '_get_graph_intro_protocol',
                True,
                False,
                not_raises(Exception),
            ),
            # Valid ID in input
            (
                '_get_graph_intro_protocol',
                False,
                True,
                not_raises(Exception),
            ),
        ],
    )
    async def test_extracted_invoice_id(
        self,
        intro,
        is_context,
        is_input,
        expected_error,
    ):
        with expected_error:
            extractor = ExtractedInvoiceId()

            intro_protocol = getattr(self, intro)(is_context, is_input)
            extractor.input(intro_protocol)
            assert extractor.is_active()

            result = await extractor.output()

            assert isinstance(result, ExtractedInvoiceIdProtocol)
            assert result.invoice_id
