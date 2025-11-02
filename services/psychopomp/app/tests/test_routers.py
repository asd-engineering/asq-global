"""
app.tests.test_routers
"""

import http
import json
import time

import pytest
from fastapi import Request
from starlette.datastructures import Headers

from app.routers.chat_webhook import is_request_signature_valid, _cache_event
from app.server import app
from app.settings import settings
from app.tests.conftest import TEST_WEBHOOK_ID, make_signature
from app.validators.models import ChannelType, ChatEventModel


async def receive():
    return {'type': 'http.request', 'body': json.dumps({}).encode()}


@pytest.mark.asyncio
class TestRequestSignatureVerification:
    @staticmethod
    def _get_headers(test_case):
        headers = [
            (
                'X-API-KEY'.encode('latin-1'),
                settings.STREAM_CHAT_API_KEY.encode('latin-1'),
            ),
            ('X-SIGNATURE'.encode('latin-1'), make_signature({}).encode('latin-1')),
            ('X-WEBHOOK-ID'.encode('latin-1'), TEST_WEBHOOK_ID.encode('latin-1')),
        ]

        if test_case == 'invalid_signature':
            headers[1] = (
                'X-SIGNATURE'.encode('latin-1'),
                '23a4a9f525aa0edcae06c1e8223a2e1ee392b56a54c2448f8c1c9c8fba104271'.encode(
                    'latin-1'
                ),
            )
        elif test_case == 'invalid_api_key':
            headers[0] = (
                'X-API-KEY'.encode('latin-1'),
                '23a4a9f525aa0edcae06c1e8'.encode('latin-1'),
            )
        return headers

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_signature',
            'invalid_signature',
            'invalid_api_key',
        ],
    )
    async def test_request_signature_verification(self, test_case):
        headers = self._get_headers(test_case)
        request = Request(
            scope={
                'type': 'http',
                'method': 'POST',
                'headers': headers,
            },
            receive=receive,
        )
        request._headers = Headers(
            headers={key.decode(): value.decode() for key, value in headers}
        )
        is_request_valid, webhook_id = await is_request_signature_valid(request)

        assert is_request_valid == (test_case == 'valid_signature')
        assert webhook_id == headers[2][1].decode()


@pytest.mark.asyncio
class TestCacheEvent:
    @staticmethod
    def _get_time(test_case, first_event_score):
        polling_time = time.time()

        if test_case in (
            'polling_time_bigger_than_stored_event_score',
            'duplicated_events_received',
        ):
            polling_time = time.time() + settings.POLLING_DELAY
        elif test_case == 'polling_time_for_one_event_fits_for_other_not':
            polling_time = first_event_score + settings.POLLING_DELAY

        return polling_time

    @pytest.mark.parametrize(
        'test_case',
        [
            'polling_time_is_too_early',  # must return no events
            'polling_time_bigger_than_stored_event_score',  # must return one event
            'polling_time_for_one_event_fits_for_other_not',  # must return one event
            'duplicated_events_received',  # must return one event
        ],
    )
    async def test_cache_event(self, new_chat_message, mocked_redis, test_case):
        first_event = ChatEventModel.parse_obj(new_chat_message)
        await _cache_event(cache=mocked_redis, event=first_event)
        first_event_score = time.time()

        if test_case == 'polling_time_for_one_event_fits_for_other_not':
            second_event = ChatEventModel.parse_obj(new_chat_message)
            second_event.channel_type = ChannelType.BOOKING.value
            await _cache_event(cache=mocked_redis, event=second_event)
        elif test_case == 'duplicated_events_received':
            await _cache_event(cache=mocked_redis, event=first_event)

        min_score = 0
        current_poll_score = self._get_time(test_case, first_event_score)
        scored_events = await mocked_redis.zrangebyscore(
            name=settings.SCORED_CHAT_EVENTS_KEY,
            min=min_score,
            max=current_poll_score,
            withscores=True,
        )

        if test_case == 'polling_time_is_too_early':
            assert not scored_events
        else:
            assert len(scored_events) == 1


@pytest.mark.asyncio
class TestChatWebhook:
    @staticmethod
    def _get_request_signature(request_body):
        return make_signature(request_body)

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request',
            'empty_request_body',
            'signature_not_valid',
            'not_chat_related_event',
            'chat_event_but_not_new_message',
        ],
    )
    async def test_chat_webhook(
        self,
        test_client,
        mocked_redis,
        test_case,
        user_updated_message,
        read_chat_message,
        new_chat_message,
    ):
        app.redis = mocked_redis

        test_case_request_body_map = {
            'valid_request': new_chat_message,
            'empty_request_body': {},
            'signature_not_valid': {'a': 'b'},
            'not_chat_related_event': user_updated_message,
            'chat_event_but_not_new_message': read_chat_message,
        }

        response = test_client.post(
            '/chat/',
            headers={
                'X-Webhook-Id': TEST_WEBHOOK_ID,
                'X-Api-Key': settings.STREAM_CHAT_API_KEY,
                'X-Signature': self._get_request_signature(
                    test_case_request_body_map[test_case]
                ),
            },
            json=test_case_request_body_map[test_case]
            if test_case != 'signature_not_valid'
            else {},
        )

        if test_case in (
            'empty_request_body',
            'not_chat_related_event',
            'chat_event_but_not_new_message',
        ):
            assert response.status_code == http.HTTPStatus.OK
            assert response.json() == {'result': 'OK'}
        elif test_case == 'signature_not_valid':
            assert response.status_code == http.HTTPStatus.UNAUTHORIZED
            assert response.json() == {
                'message': f'Request signature verification failed for webhook {TEST_WEBHOOK_ID}'
            }
        elif test_case == 'new_chat_message':
            assert response.status_code == http.HTTPStatus.OK
            assert response.json() == new_chat_message

            # check the message got stored in Redis
            scored_events = await mocked_redis.zrangebyscore(
                name=settings.SCORED_CHAT_EVENTS_KEY,
                min=0,
                max=time.time() + settings.POLLING_DELAY,
                withscores=True,
            )
            assert scored_events
            assert scored_events[0] == new_chat_message


@pytest.mark.asyncio
class TestBeforeMessageSentWebhook:
    @staticmethod
    def _get_request_signature(request_body):
        return make_signature(request_body)

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request',
            'valid_request_with_email',
            'empty_request_body',
            'signature_not_valid',
            'no_message_in_payload',
            'no_text_in_message',
            'channel_type_venue',
            'channel_type_booking',
        ],
    )
    async def test_before_message_sent_webhook(
        self, test_client, mocked_redis, test_case, before_message_sent_payload
    ):
        app.redis = mocked_redis

        test_case_request_body_map = {
            'empty_request_body': {},
            'signature_not_valid': before_message_sent_payload,
            'valid_request': before_message_sent_payload,
        }

        if test_case == 'no_message_in_payload':
            payload_with_no_message = before_message_sent_payload
            payload_with_no_message.pop('message')
            test_case_request_body_map[
                'no_message_in_payload'
            ] = payload_with_no_message

        if test_case == 'no_text_in_message':
            payload_with_no_text = before_message_sent_payload
            payload_with_no_text['message']['text'] = None
            test_case_request_body_map['no_text_in_message'] = payload_with_no_text

        if test_case == 'valid_request_with_email':
            payload_with_email = before_message_sent_payload
            payload_with_email['message']['text'] = 'Test email is admin@asq.global'
            test_case_request_body_map['valid_request_with_email'] = payload_with_email

        if test_case == 'channel_type_venue':
            payload = before_message_sent_payload
            payload['channel']['type'] = ChannelType.VENUE.value
            test_case_request_body_map['channel_type_venue'] = payload

        if test_case == 'channel_type_booking':
            payload = before_message_sent_payload
            payload['channel']['type'] = ChannelType.BOOKING.value
            test_case_request_body_map['channel_type_booking'] = payload

        response = test_client.post(
            '/moderate/',
            headers={
                'X-Webhook-Id': TEST_WEBHOOK_ID,
                'X-Api-Key': settings.STREAM_CHAT_API_KEY,
                'X-Signature': self._get_request_signature(
                    test_case_request_body_map[test_case]
                )
                if test_case != 'signature_not_valid'
                else '83752iyegkjhgkg',
            },
            json=test_case_request_body_map[test_case],
        )

        if test_case in (
            'no_message_in_payload',
            'no_text_in_message',
            'valid_request',
            'channel_type_venue',
        ):
            assert response.status_code == http.HTTPStatus.OK
            assert response.json() == test_case_request_body_map[test_case]
        elif test_case == 'valid_request_with_email':
            assert response.status_code == http.HTTPStatus.OK

            expected_payload = test_case_request_body_map[test_case]
            # expected_payload['message']['text'] = 'Test email is a****@********l'
            assert response.json() == expected_payload
        elif test_case == 'empty_request_body':
            assert response.status_code == http.HTTPStatus.OK
            assert not response.json()
        elif test_case == 'signature_not_valid':
            assert response.status_code == http.HTTPStatus.UNAUTHORIZED
            assert response.json() == {
                'message': f'Request signature verification failed for webhook {TEST_WEBHOOK_ID}'
            }
