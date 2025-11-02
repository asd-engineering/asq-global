"""
tests.test_localize_payload
"""

import pytest

from nats_node.transports import EmailSender
from tests.conftest import not_raises


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'payload,locale,translation_key,expected_value,expected_error',
    [
        # EN payload, configuration type localization
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'CONFIGURATION',
                        'configuration_name': 'U_SHAPE',
                    }
                ]
            },
            'en',
            'configurations',
            'U-Shape',
            not_raises(Exception),
        ),
        # NL payload, configuration type localization
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'CONFIGURATION',
                        'configuration_name': 'U_SHAPE',
                    }
                ]
            },
            'nl',
            'configurations',
            'U-vorm',
            not_raises(Exception),
        ),
        # EN payload, service name localization
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'SERVICE',
                        'service_name': 'sound_system_incl_mic',
                    }
                ]
            },
            'en',
            'facility',
            'Sound system, incl. microphone',
            not_raises(Exception),
        ),
        # NL payload, service name localization
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'SERVICE',
                        'service_name': 'coffee_tea_is_served',
                    }
                ]
            },
            'nl',
            'facility',
            'Koffie en thee, geserveerd',
            not_raises(Exception),
        ),
        # NL payload, nothing to localize
        (
            {'order_items': [{'order_item_type': 'SPACE', 'space_name': '#101'}]},
            'nl',
            'facility',
            None,
            not_raises(Exception),
        ),
        # NL payload, nothing to localize, locale in UPPERCASE
        (
            {'order_items': [{'order_item_type': 'SPACE', 'space_name': '#101'}]},
            'NL',
            'facility',
            None,
            not_raises(Exception),
        ),
        # NL payload, missing required fields (locale)
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'SERVICE',
                        'service_name': 'coffee_tea_is_served',
                    }
                ]
            },
            None,
            'facility',
            None,
            pytest.raises(ValueError),
        ),
        # NL payload, wrong translation key
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'SERVICE',
                        'service_name': 'coffee_tea_is_served',
                    }
                ]
            },
            'nl',
            'wrong key',
            None,
            not_raises(Exception),
        ),
        # NL payload, wrong locale
        (
            {
                'order_items': [
                    {
                        'order_item_type': 'SERVICE',
                        'service_name': 'coffee_tea_is_served',
                    }
                ]
            },
            'ua',
            'facility',
            None,
            pytest.raises(FileNotFoundError),
        ),
    ],
)
async def test_localize_payload(
    payload, locale, translation_key, expected_value, expected_error
):
    with expected_error:
        localized_payload = await EmailSender().localize_payload(locale, payload)

        assert isinstance(localized_payload, dict)

        if translation_key == 'configurations':
            assert payload['order_items'][0].get('configuration_name') == expected_value
        elif translation_key == 'facility':
            assert payload['order_items'][0].get('service_name') == expected_value
