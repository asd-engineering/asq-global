"""
tests.test_set_urls
"""

import urllib.parse

import pytest

from base import settings
from nats_node.transports import EmailSender


TEST_EMAIL = 'test@asq.global'
TEST_EMAIL_TOKEN = 'a3cfbd7f'
TEST_BOOKING_ID = '1251'
TEST_CHAT_ID = '0a18b6f8a0e0062d9c82b7e0d45ce879'
TEST_UTM_CAMPAIGN_ID = 'booking_paid'
TEST_UTM_CAMPAIGN_NAME = 'booking_paid'
TEST_UTM_CAMPAIGN_SOURCE = 'email'
TEST_UTM_CAMPAIGN_MEDIUM = 'email'
TEST_REDIRECT_URL = 'https://asq.global/vendor'


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'test_case',
    [
        'booking_in_payload',
        'chat_in_payload',
        'email_token_in_payload',
        'no_urls_in_payload',
        'redirect_url_provided',
        'redirect_url_with_utm_tags_provided',
        'space_in_payload',
        'space_with_locale_token_and_utm',
        'space_with_booking_and_utm',
        'utm_tags_in_payload',
    ],
)
async def test_set_urls(test_case):
    utm_tags = {
        'utm_id': TEST_UTM_CAMPAIGN_ID,
        'utm_medium': TEST_UTM_CAMPAIGN_MEDIUM,
        'utm_source': TEST_UTM_CAMPAIGN_SOURCE,
        'utm_campaign': TEST_UTM_CAMPAIGN_NAME,
    }
    test_case_payload_map = {
        'booking_in_payload': {
            'booking': {'booking_id': TEST_BOOKING_ID},
        },
        'chat_in_payload': {
            'chat_id': TEST_CHAT_ID,
        },
        'email_token_in_payload': {
            'email_token': TEST_EMAIL_TOKEN,
        },
        'no_urls_in_payload': {},
        'redirect_url_provided': {
            'redirect_url': TEST_REDIRECT_URL,
        },
        'redirect_url_with_utm_tags_provided': {
            'redirect_url': TEST_REDIRECT_URL,
            'utm_tags': utm_tags,
        },
        'space_in_payload': {
            'space': {'space_url': '/m7MFA5M7/ovvice-amsterdam/101'},
        },
        'space_with_booking_and_utm': {
            'space': {'space_url': '/m7MFA5M7/ovvice-amsterdam/101'},
            'booking': {'booking_id': TEST_BOOKING_ID},
            'utm_tags': utm_tags,
        },
        'space_with_locale_token_and_utm': {
            'space': {'space_url': '/m7MFA5M7/ovvice-amsterdam/101'},
            'utm_tags': utm_tags,
            'locale': 'EN',
            'email_token': TEST_EMAIL_TOKEN,
        },
        'utm_tags_in_payload': {
            'utm_tags': utm_tags,
        },
    }
    test_case_expected_url_map = {
        'booking_in_payload': (
            f'http://localhost:3000?redirect_url={urllib.parse.quote_plus(f"/bookings/{TEST_BOOKING_ID}")}'
        ),
        'chat_in_payload': f'http://localhost:3000?redirect_url={urllib.parse.quote_plus(f"/chat/{TEST_CHAT_ID}")}',
        'email_token_in_payload': f'http://localhost:3000?email_token={urllib.parse.quote_plus(TEST_EMAIL_TOKEN)}',
        'no_urls_in_payload': settings.SITE_URL,
        'redirect_url_provided': TEST_REDIRECT_URL,
        'redirect_url_with_utm_tags_provided': f'{TEST_REDIRECT_URL}?{urllib.parse.urlencode(utm_tags)}',
        'space_in_payload': (
            'http://localhost:3000?redirect_url='
            f'{urllib.parse.quote_plus("/customer/space/m7MFA5M7/ovvice-amsterdam/101")}'
        ),
        'utm_tags_in_payload': f'http://localhost:3000?{urllib.parse.urlencode(utm_tags)}',
    }

    payload = EmailSender().set_payload_urls(test_case_payload_map[test_case])

    assert isinstance(payload, dict)

    if test_case == 'space_in_payload':
        assert (
            payload.get('space', {}).get('space_url')
            == test_case_expected_url_map[test_case]
        )
    elif test_case == 'booking_in_payload':
        assert (
            payload.get('booking', {}).get('booking_url')
            == test_case_expected_url_map[test_case]
        )
    elif test_case == 'chat_in_payload':
        assert payload.get('chat_link') == test_case_expected_url_map[test_case]
    elif test_case in (
        'email_token_in_payload',
        'utm_tags_in_payload',
        'redirect_url_provided',
        'redirect_url_with_utm_tags_provided',
    ):
        assert payload.get('site_url') == test_case_expected_url_map[test_case]
    elif test_case == 'space_with_locale_token_and_utm':
        assert 'email_token' in payload.get('space', {}).get('space_url')
        assert 'utm_id' in payload.get('space', {}).get('space_url')
        assert 'utm_source' in payload.get('space', {}).get('space_url')
        assert 'utm_campaign' in payload.get('space', {}).get('space_url')
        assert 'utm_medium' in payload.get('space', {}).get('space_url')
        assert 'customer' in payload.get('space', {}).get('space_url')
        assert 'utm_id' in payload.get('site_url')
    elif test_case == 'no_urls_in_payload':
        assert payload.get('site_url') == settings.SITE_URL
    elif test_case == 'space_with_booking_and_utm':
        assert 'utm_id' in payload.get('space', {}).get('space_url')
        assert 'utm_source' in payload.get('booking', {}).get('booking_url')
        assert 'utm_id' in payload.get('site_url')
        assert 'utm_campaign' in payload.get('site_url')
