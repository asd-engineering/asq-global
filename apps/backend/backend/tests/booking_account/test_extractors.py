"""
backend.tests.booking_account.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking_account.extractors.extracted_booking_payer_details import (
    ExtractedBookingPayerDetails,
)
from backend.apps.booking_account.extractors.protocols import (
    ExtractedBookingPayerDetailsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedBookingPayerDetails:
    @staticmethod
    def _get_intro_protocol_with_payer_details(fields):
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
                {
                    'booking_id': 1,
                    'email': 'a@aaa.com',
                    'full_name': 'J J',
                    'phone_number': {
                        'formatted_number': '+380500000000',
                        'region_code': 'UA',
                        'phone_usage_type': 'LOGIN',
                    },
                },
                not_raises(Exception),
            ),
            # Invalid fields
            (
                {'booking_id': 1, 'full_name': 'L L'},
                pytest.raises(JsonBadRequest),
            ),
            # Phone number format as string
            (
                {
                    'booking_id': 1,
                    'email': 'a@aaa.com',
                    'full_name': 'J J',
                    'phone_number': '+380500000000',
                },
                not_raises(Exception),
            ),
        ],
    )
    async def test_extracted_booking_payer_details(
        self, fields, expected_error
    ):
        extracted_payer_details = ExtractedBookingPayerDetails()

        extracted_payment_fields_protocol = (
            self._get_intro_protocol_with_payer_details(fields)
        )
        extracted_payer_details.input(extracted_payment_fields_protocol)
        assert extracted_payer_details.is_active()

        with expected_error:
            result = await extracted_payer_details.output()

            assert isinstance(result, ExtractedBookingPayerDetailsProtocol)
            assert result.payer_details
