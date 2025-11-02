"""
tests.test_transports
"""

import json

import pytest

from base import settings
from nats_node.mixins import HelperMixin
from nats_node.transports import EmailSender, SMSSender
from tests.conftest import EMAIL_SENDER, not_raises


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'event_name,payload,expected_error',
    [
        # Login email
        (
            'login_email_verification',
            {
                'locale': 'en',
                'name': 'Test',
                'email': 'person_1932@asq.global',
                'verification_link': 'http://localhost',
            },
            not_raises(Exception),
        ),
        # Signup email
        (
            'signup_email_verification',
            {
                'locale': 'en',
                'name': 'Test',
                'email': 'person_1932@asq.global',
                'verification_link': 'http://localhost',
            },
            not_raises(Exception),
        ),
        # Email is missing
        (
            'signup_email_verification',
            {
                'locale': 'en',
                'name': 'Test',
                'email': '',
                'verification_link': 'http://localhost',
            },
            pytest.raises(ValueError),
        ),
        # Locale is missing
        (
            'signup_email_verification',
            {
                'locale': '',
                'name': 'Test',
                'email': 'person_1932@asq.global',
                'verification_link': 'http://localhost',
            },
            not_raises(Exception),
        ),
    ],
)
async def test_send_email(template_engine, event_name, payload, expected_error):
    helper = HelperMixin()
    sender = EmailSender()

    with expected_error:
        resp = await sender.send(event_name=event_name, payload=payload.copy())
        assert resp

        locale = payload['locale'] or 'nl'
        message = await helper.get_locales_object(
            locale=locale, root='email', key=event_name
        )

        email_slogan = await helper.get_locales_object(
            locale=locale, root='email', key='email_slogan'
        )
        email_slogan = email_slogan.get('text')
        unsubscribe = await helper.get_locales_object(
            locale=locale, root='email', key='unsubscribe'
        )

        text = message.get('text', '')
        button_text = message.get('button_text', '')
        addressee = message.get('addressee', '')
        formatted_addressee = addressee.format(**payload)
        formatted_text = text.format(**payload)

        expected_html = template_engine.get_template(
            event_name,
            email_content=formatted_text,
            addressee=formatted_addressee,
            button_text=button_text,
            slogan=email_slogan,
            office_address=settings.OFFICE_ADDRESS,
            contact_email=settings.CONTACT_EMAIL,
            unsubscribe=unsubscribe,
            main_url=settings.SITE_URL,
            kvk=settings.KVK,
            btw=settings.BTW,
            **payload,
        )

        assert pytest.sending_result['result']['From'] == EMAIL_SENDER
        assert pytest.sending_result['result']['To'] == [payload['email']]
        assert pytest.sending_result['result']['Subject'] == message['title']
        assert pytest.sending_result['result']['HtmlBody'] == expected_html


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'event_name,payload,expected_error',
    [
        #  Login sms, payload is a dict
        (
            'login_sms_verification',
            {
                'locale': 'en',
                'name': 'Test',
                'phone': '+380500500505',
                'code': '7466',
                'verification_link': 'http://localhost',
            },
            not_raises(Exception),
        ),
        #  Payout failure batch delivery, payload is a list of dicts
        #  There are multiple recipients within the same locale with the same message content
        #  (batch admin notification) - only 1 request to Spryng must be executed
        (
            'payout_failure',
            [
                {
                    'locale': 'en',
                    'name': 'Admin',
                    'phone': '+380500500505',
                    'order_id': 1,
                    'payout_status': 'DUPLICATED_REQUEST',
                },
                {
                    'locale': 'en',
                    'name': 'Admin1',
                    'phone': '+380500500506',
                    'order_id': 1,
                    'payout_status': 'DUPLICATED_REQUEST',
                },
            ],
            not_raises(Exception),
        ),
        #  Payout failure batch delivery, payload is a list of dicts
        #  There are multiple recipients within DIFFERENT locales with the same message content
        #  (batch admin notification) - 2 request to Spryng must be executed, one for each locale
        (
            'payout_failure',
            [
                {
                    'locale': 'en',
                    'name': 'Admin',
                    'phone': '+380500500505',
                    'order_id': 1,
                    'payout_status': 'DUPLICATED_REQUEST',
                },
                {
                    'locale': 'nl',
                    'name': 'Admin1',
                    'phone': '+380500500506',
                    'order_id': 1,
                    'payout_status': 'DUPLICATED_REQUEST',
                },
            ],
            not_raises(Exception),
        ),
    ],
)
async def test_send_sms(event_name, payload, expected_error):
    sender = SMSSender()

    with expected_error:
        resp = await sender.send(
            event_name=event_name, payload=payload.copy(), task_queue_id=None
        )
        assert not resp

        assert pytest.sending_result['result']
        assert (
            pytest.sending_result['result']['recipients'] == [payload['phone']]
            if isinstance(payload, dict)
            else {recipient['phone'] for recipient in payload}
        )
        assert pytest.sending_result['result']['message']

        # check the number of batch requests
        assert (
            pytest.sending_result['sent']
            == len({recipient['locale'] for recipient in payload})
            if isinstance(payload, list)
            else 1
        )
