"""
tests.test_recipients
"""

import pytest

from nats_node.mixins import HelperMixin
from tests.conftest import not_raises


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'payload,expected_error,expected_length',
    [
        # Single recipient
        (
            {
                'locale': 'en',
                'name': 'Test',
                'email': 'person_1932@asq.global',
                'verification_link': 'http://localhost',
            },
            not_raises(Exception),
            1,
        ),
        # Multiple recipients
        (
            {
                'locale': 'en',
                'name': 'Test',
                'emails': ['person_1932@asq.global', 'person_1933@asq.global'],
                'verification_link': 'http://localhost',
            },
            not_raises(Exception),
            2,
        ),
        # No recipients in a payload
        (
            {'locale': 'en', 'name': 'Test', 'verification_link': 'http://localhost'},
            pytest.raises(ValueError),
            None,
        ),
    ],
)
async def test_define_email_recipients(payload, expected_error, expected_length):
    with expected_error:
        recipients = HelperMixin().define_email_recipients(payload)
        assert isinstance(recipients, list)
        assert len(recipients) == expected_length
