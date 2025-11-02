"""
backend.tests.calendar.test_listeners
"""

import json
from datetime import datetime

import pytest
from pycronofy import Client
from pydantic.dataclasses import dataclass

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.calendar.listeners.event_status_change import (
    calendar_event_expired,
    calendar_event_paid,
)
from backend.apps.calendar.stores.calendar_client import cipher_token
from backend.apps.event.types import EventNames
from backend.tests.calendar_client_mock import (
    DUMMY_CALENDAR_ACCESS_TOKEN,
    DUMMY_CALENDAR_ID,
    DUMMY_CALENDAR_REFRESH_TOKEN,
    DUMMY_CALENDAR_EVENT,
)


def read_events(self, *args, **kwargs):
    @dataclass
    class CalendarEvent:
        @staticmethod
        def all(*a, **k):
            first_event = DUMMY_CALENDAR_EVENT
            second_event = DUMMY_CALENDAR_EVENT.copy()
            second_event['start'] = f'{datetime.now():%Y-%m-%d}'
            second_event['end'] = f'{datetime.now():%Y-%m-%d}'
            second_event['event_id'] = 'a1959d6'
            third_event = DUMMY_CALENDAR_EVENT.copy()
            third_event['start'] = datetime.now()
            third_event['end'] = datetime.now()
            third_event['event_id'] = 'a1959d7'
            return [first_event, second_event, third_event]

    return CalendarEvent()


@pytest.mark.asyncio
class TestListeners:
    @pytest.mark.parametrize('has_payload', [True, False])
    async def test_calendar_event_expired(
        self, db_protocol_rollback, has_payload, monkeypatch
    ):
        conn = db_protocol_rollback.connection

        monkeypatch.setattr(
            Client,
            'is_authorization_expired',
            lambda *args, **kwargs: False,
            raising=False,
        )

        monkeypatch.setattr(
            Client,
            'refresh_authorization',
            lambda *args, **kwargs: True,
            raising=False,
        )

        monkeypatch.setattr(
            Client,
            'read_events',
            read_events,
            raising=False,
        )

        monkeypatch.setattr(
            Client,
            'delete_event',
            lambda *args, **kwargs: True,
            raising=False,
        )

        if has_payload:
            payload = json.dumps(
                [
                    {
                        'calendar_id': DUMMY_CALENDAR_ID,
                        'access_token': cipher_token(
                            DUMMY_CALENDAR_ACCESS_TOKEN
                        ),
                        'refresh_token': cipher_token(
                            DUMMY_CALENDAR_REFRESH_TOKEN
                        ),
                        'expires_in': f'{datetime.now():%Y-%m-%d %H:%M}',
                        'booking_hash': '51a03f4',
                    }
                ]
            )
        else:
            payload = ''

        await calendar_event_expired(
            conn=conn,
            pid=1234,
            channel=EventNames.BOOKING_EXPIRED,
            payload=payload,
        )

    @pytest.mark.parametrize('has_payload', [True, False])
    async def test_calendar_event_paid(
        self, db_protocol_rollback, has_payload, monkeypatch
    ):
        conn = db_protocol_rollback.connection

        monkeypatch.setattr(
            Client,
            'is_authorization_expired',
            lambda *args, **kwargs: False,
            raising=False,
        )

        monkeypatch.setattr(
            Client,
            'refresh_authorization',
            lambda *args, **kwargs: True,
            raising=False,
        )

        monkeypatch.setattr(
            Client,
            'read_events',
            read_events,
            raising=False,
        )

        monkeypatch.setattr(
            Client,
            'upsert_event',
            lambda *args, **kwargs: True,
            raising=False,
        )

        if has_payload:
            payload = json.dumps(
                [
                    {
                        'calendar_id': DUMMY_CALENDAR_ID,
                        'access_token': DUMMY_CALENDAR_ACCESS_TOKEN,
                        'refresh_token': DUMMY_CALENDAR_REFRESH_TOKEN,
                        'expires_in': f'{datetime.now():%Y-%m-%d %H:%M}',
                        'booking_hash': '51a03f4',
                        'booking_status': BookingStatusTypes.PAID,
                        'meeting_name': 'Meeting name',
                    }
                ]
            )
        else:
            payload = ''

        await calendar_event_paid(
            conn=conn,
            pid=1234,
            channel=EventNames.BOOKING_EXPIRED,
            payload=payload,
        )
