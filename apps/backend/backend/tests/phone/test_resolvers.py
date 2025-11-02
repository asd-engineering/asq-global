"""
backend.tests.phone.test_resolvers
"""

import pytest
from pydantic import ValidationError

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestPhoneValidity(GQLReadingMixin):
    """
    Test for the `phone_validity` query
    """

    GQL_FILE_PATH = 'tests/phone/queries/phone_validity.gql'

    @pytest.mark.parametrize(
        'phone_input,expected_error',
        [
            # Valid phone number
            (
                {
                    'formatted_number': '020 244 2915',
                    'region_code': 'NL',
                    'phone_usage_type': 'GENERAL',
                },
                not_raises(ValidationError),
            ),
            # Invalid phone number
            (
                {
                    'formatted_number': '020 244 291',
                    'region_code': 'NL',
                    'phone_usage_type': 'GENERAL',
                },
                pytest.raises(AttributeError),
            ),
        ],
    )
    async def test_phone_validity(
        self, ttftt_engine, ttftt_engine_context, phone_input, expected_error
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'input': phone_input},
        )
        with expected_error:
            assert result.get('data').get('phone_validity')
            assert result.get('data').get('phone_validity').get('is_valid')
