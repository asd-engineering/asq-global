"""
tests.conftest
"""

import asyncio
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import pytest

from base import settings
from base.settings import WorkEnv
from nats_node.services.email_client import POSTMARK_CLIENT
from template_engine.template_engine import TemplateEngine


EMAIL_SENDER = 'admin@asq.global'


def pytest_configure():
    pytest.sending_result = {}


@pytest.fixture(scope='session')
def event_loop():
    """
    https://github.com/pytest-dev/pytest-asyncio/issues/75
    """
    return asyncio.get_event_loop()


@pytest.fixture(scope='session')
def template_engine():
    template_engine = TemplateEngine()
    template_engine.configure()
    return template_engine


@contextmanager
def not_raises(exception):
    try:
        yield
    except exception:
        raise pytest.fail(f'DID RAISE {exception}') from exception


@pytest.fixture(autouse=True)
def mocked_postmark_client(monkeypatch):
    class Emails:
        @dataclass
        class Email:
            args: Any
            kwargs: Any

            def __init__(self, *args, **kwargs):
                self.args = args
                self.kwargs = kwargs

            def send(self):
                pytest.sending_result = {'result': self.kwargs}
                return {'task_id': 1}

    client = POSTMARK_CLIENT

    monkeypatch.setattr(client, 'emails', Emails)


@pytest.yield_fixture(autouse=True)
async def mocked_spryng_client(monkeypatch):
    async def _mocked_message(*args, **kwargs):
        pytest.sending_result['result'] = kwargs

        if not pytest.sending_result.get('sent'):
            pytest.sending_result['sent'] = 1
        else:
            pytest.sending_result['sent'] += 1

    monkeypatch.setattr('nats_node.transports.SpryngClient.message', _mocked_message)

    # disable develop mode in test to get message been sent via the SDK client
    # instead of printing to logs
    current_work_env = settings.WORK_ENV
    settings.WORK_ENV = WorkEnv.PRODUCTION

    yield

    # set work env back to the initial value
    settings.WORK_ENV = current_work_env

    pytest.sending_result['sent'] = 0
