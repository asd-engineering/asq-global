"""
app.tests.conftest
"""

import hashlib
import hmac
import json
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import fakeredis.aioredis
from fastapi.testclient import TestClient
import pytest
from stream_chat import StreamChatAsync

from app.server import app
from app.settings import settings


TEST_WEBHOOK_ID = 'e1747b3b-d16e-49c8-bd4a-0d8785b03317'
TEST_EMAIL_TOKEN = 'ed0dd2ff7'


@pytest.fixture(scope='session')
def test_client():
    yield TestClient(app)


@contextmanager
def not_raises(exception):
    try:
        yield
    except exception:
        raise pytest.fail(f'DID RAISE {exception}') from exception


@pytest.fixture
async def mocked_redis():
    """
    Mock for Redis
    https://github.com/kblin/mockaioredis
    """

    yield fakeredis.aioredis.FakeRedis()


@pytest.fixture
async def mocked_nats():
    """
    Mock for NATS
    """

    class Nats:
        async def publish(self, *args, **kwargs):
            pass

    yield Nats()


def make_signature(request_body):
    return hmac.new(
        key=settings.STREAM_CHAT_API_SECRET.encode(),
        msg=json.dumps(request_body).encode(),
        digestmod=hashlib.sha256,
    ).hexdigest()


def _get_json_from_file(path: str) -> Any:
    path = Path(__file__).resolve().parents[1] / 'tests' / 'data_examples' / path
    if not (path.exists() and path.is_file()):
        raise FileNotFoundError(f'File does not exist: {path}')

    with open(path) as json_file:
        return json.load(json_file)


@pytest.fixture
def new_chat_message():
    data_example_filename = 'new_chat_message_webhook_event.json'
    return _get_json_from_file(data_example_filename)


@pytest.fixture
def read_chat_message():
    data_example_filename = 'message_read_webhook_event.json'
    return _get_json_from_file(data_example_filename)


@pytest.fixture
def user_updated_message():
    data_example_filename = 'user_updated_webhook_event.json'
    return _get_json_from_file(data_example_filename)


@pytest.fixture
def before_message_sent_payload():
    data_example_filename = 'before_message_sent_webhook_event.json'
    return _get_json_from_file(data_example_filename)


@pytest.fixture(autouse=True)
async def mocked_chat_client(monkeypatch):
    def _patched_channel(*args, **kwargs):
        @dataclass
        class Channel:
            @staticmethod
            async def query(*a, **kw):
                return {
                    'channel': {
                        'booking': {
                            'booking_id': 1,
                            'booking_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                        },
                        'space': {
                            'space_name': 'Test space',
                            'venue_name': 'Test venue',
                        },
                        'venue': {
                            'venue_name': 'Test venue',
                        },
                    }
                }

        return Channel()

    client = StreamChatAsync(
        api_key='api_key_fake:',
        api_secret='api_secret_fake:',
    )

    monkeypatch.setattr(StreamChatAsync, 'channel', _patched_channel, raising=False)

    yield client

    await client.close()
