"""
backend.tests.account.test_listeners
"""

import json

import aioredis
import pytest

from backend.apps.account.listeners.email_token_generated import (
    listen_email_token_generated,
)
from backend.apps.event.types import EventNames
from backend.tests.conftest import test_settings


TEST_EMAIL_TOKEN = 'asdfghjkl'


@pytest.mark.asyncio
class TestListeners:
    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'has_no_account_id',
            'has_no_email_token',
        ],
    )
    async def test_listen_email_token_generated(
        self, test_case, web_app, db_protocol_rollback
    ):
        conn = db_protocol_rollback.connection

        payload = json.dumps(
            {
                'account_id': 1 if test_case != 'has_no_account_id' else None,
                'email_token': TEST_EMAIL_TOKEN
                if test_case != 'has_no_email_token'
                else None,
            }
        )

        url = f"redis://{test_settings.REDIS['host']}:{test_settings.REDIS['port']}/{test_settings.REDIS['db']}"
        cache = aioredis.from_url(url, encoding='utf-8', decode_responses=True)
        web_app['redis'] = cache

        await listen_email_token_generated(
            conn=conn,
            pid=1234,
            channel=EventNames.EMAIL_TOKEN_GENERATED,
            payload=payload,
            app=web_app,
        )

        # check the email token was saved to Redis
        cache = web_app['redis']
        redis_data = await cache.get(f'email_token:{TEST_EMAIL_TOKEN}')

        if test_case == 'happy_path':
            assert redis_data
            assert json.loads(redis_data).get('account_id') == 1
        else:
            assert not redis_data

        await cache.delete(f'email_token:{TEST_EMAIL_TOKEN}')
