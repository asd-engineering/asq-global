"""
backend.tests.payment.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.payment.extractors.extracted_payment_fields import (
    ExtractedPaymentFields,
)
from backend.apps.payment.extractors.extracted_payment_token import (
    ExtractedPaymentToken,
)
from backend.apps.payment.extractors.protocols import (
    ExtractedPaymentFieldsProtocol,
    ExtractedPaymentTokenProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import RequestDataError
from backend.utils.graphql_request_context import GraphQLRequestContext


REDIRECT_URL = 'https://asq.global/'


@pytest.mark.asyncio
class TestExtractedPaymentFields:
    @staticmethod
    def _get_intro_protocol_with_valid_payment_fields(fields):
        req = make_mocked_request('POST', '/')
        req['input'] = fields
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'fields,expected_error',
        [
            # Valid fields
            (
                {'booking_id': 1, 'redirect_url': REDIRECT_URL},
                not_raises(Exception),
            ),
            # Invalid fields
            (
                {'booking_id': 1, 'redirect_url': 'not_valid_url'},
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_payment_fields(self, fields, expected_error):
        extracted_payment_fields = ExtractedPaymentFields()

        extracted_payment_fields_protocol = (
            self._get_intro_protocol_with_valid_payment_fields(fields)
        )
        extracted_payment_fields.input(extracted_payment_fields_protocol)
        assert extracted_payment_fields.is_active()

        with expected_error:
            result = await extracted_payment_fields.output()

            assert isinstance(result, ExtractedPaymentFieldsProtocol)
            assert hasattr(result, 'payment_fields')
            assert result.payment_fields.model_dump() == fields


@pytest.mark.asyncio
class TestExtractedPaymentToken:
    @staticmethod
    def _get_intro_protocol(has_token):
        def _post():
            return {'id': '1'} if has_token else {}

        req = make_mocked_request('POST', '/')
        req.post = make_mocked_coro(_post())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'has_token,expected_error',
        [
            (True, not_raises(RequestDataError)),
            (False, pytest.raises(RequestDataError)),
        ],
    )
    async def test_extracted_payment_token(self, has_token, expected_error):
        extracted_payment_token = ExtractedPaymentToken()

        intro_protocol = self._get_intro_protocol(has_token)
        extracted_payment_token.input(intro_protocol)
        assert extracted_payment_token.is_active()

        with expected_error:
            result = await extracted_payment_token.output()
            assert isinstance(result, ExtractedPaymentTokenProtocol)
            assert result.token
