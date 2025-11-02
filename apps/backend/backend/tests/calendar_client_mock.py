"""
backend.tests.calendar.calendar_client.mock
"""

from datetime import datetime

import pytz
from pycronofy import Client
from pydantic.dataclasses import dataclass

from backend.apps.calendar.types import CalendarProviderType


CRONOFY_AUTH_LINK = (
    'https://app-de.cronofy.com/oauth/authorize?response_type=code&client_id='
    'lY9U1TS4aMTq5ZmxVZcsaoGDwK8wlN1q&redirect_uri=https%3A%2F%2Fdev.asq.global&scope='
    'read_write&state=ASQGlobal&provider_name=&avoid_linking=False'
)
DUMMY_CALENDAR_ID = 'cal_YDYVaIqNCQBf8H9S_xMZkM3kxxJ5ECoQJespuTB'
DUMMY_CALENDAR_CHANNEL_ID = 'ch_YDYVaIqNCQBf8H9Q'
DUMMY_CALENDAR_PROFILE_ID = 'pro_YDYVaIqNCQBf8H9Q'
DUMMY_CALENDAR_ACCESS_TOKEN = 'bjAx-unX_JaO_4DFofqMCncgU86Cu2_b'
DUMMY_CALENDAR_REFRESH_TOKEN = 'NsrMFDdqCU24fQ2vrdiAX-l2xwLtN-QR'
DUMMY_CALENDAR_PROFILE_NAME = 'test@asq.global'
DUMMY_CALENDAR_PROVIDER_NAME = CalendarProviderType.GOOGLE.value
DUMMY_CALENDAR = {
    'calendar_deleted': False,
    'calendar_id': DUMMY_CALENDAR_ID,
    'calendar_name': 'Calendar name',
    'profile_id': DUMMY_CALENDAR_PROFILE_ID,
    'profile_name': DUMMY_CALENDAR_PROFILE_NAME,
    'account_id': 1,
    'space_id': 1,
    'provider_name': DUMMY_CALENDAR_PROVIDER_NAME,
    'is_new': True,
}
DUMMY_CALENDAR_EVENT = {
    'calendar_id': DUMMY_CALENDAR_ID,
    'event_id': 'a1959d5',
    'event_uid': None,
    'summary': 'Event summary',
    'description': None,
    'start': {'time': datetime.now()},
    'end': {'time': datetime.now()},
    'deleted': False,
    'created': datetime.now(),
    'updated': datetime.now(),
    'attendees': None,
}
DUMMY_AUTH_CODE = 'd8aFq2Ln9a7opyg6Vq4ouUQW_zPeoY0M'
DUMMY_CALENDAR_EVENT_UID = 'evt_external_60f7eb495e8ce6004d4453d3'


class MockedClient(Client):
    class Auth:
        __slots__ = [
            'client_id',
            'client_secret',
            'access_token',
            'refresh_token',
            'token_expiration',
        ]
        __dict__ = {}

        def __init__(
            self,
            client_id=None,
            client_secret=None,
            access_token=None,
            refresh_token=None,
            token_expiration=None,
        ):
            self.client_id = client_id
            self.client_secret = client_secret
            self.access_token = access_token
            self.refresh_token = refresh_token
            self.token_expiration = token_expiration

    _raise_errors: bool

    def __init__(
        self,
        client_id=None,
        client_secret=None,
        access_token=None,
        refresh_token=None,
        token_expiration=None,
        data_center=None,
        raise_errors=False,
    ):
        super().__init__(
            client_id,
            client_secret,
            access_token,
            refresh_token,
            token_expiration,
            data_center,
        )
        self.auth = self.Auth(
            client_id,
            client_secret,
            access_token,
            refresh_token,
            token_expiration,
        )
        self._raise_errors = raise_errors

    def is_mock(self):
        return True

    def is_authorization_expired(self, *args, **kwargs):
        return False

    def refresh_authorization(self, *args, **kwargs):
        return {
            'access_token': DUMMY_CALENDAR_ACCESS_TOKEN,
            'refresh_token': DUMMY_CALENDAR_REFRESH_TOKEN,
            'token_expiration': f'{datetime.now(tz=pytz.utc):%Y-%m-%d %H:%M:%S}',
        }

    def user_auth_link(self, *args, **kwargs):
        state_token = kwargs.get('state')
        provider_name = kwargs.get('provider_name')
        redirect_uri = kwargs.get('redirect_uri')
        return (
            'https://app-de.cronofy.com/oauth/authorize?response_type=code&client_id='
            f'lY9U1TS4aMTq5ZmxVZcsaoGDwK8wlN1q&redirect_uri={redirect_uri}&scope='
            f'read_write&state={state_token}&provider_name={provider_name}&avoid_linking=False'
        )

    def list_calendars(self, *args, **kwargs):
        if self._raise_errors:
            raise Exception('Error')

        google_calendar = DUMMY_CALENDAR
        outlook_calendar = DUMMY_CALENDAR.copy()
        outlook_calendar['provider_name'] = CalendarProviderType.OUTLOOK.value
        deleted_calendar = DUMMY_CALENDAR.copy()
        deleted_calendar['calendar_deleted'] = True
        return [google_calendar, outlook_calendar, deleted_calendar]

    def read_events(self, *args, **kwargs):
        if self._raise_errors:
            raise Exception('Error')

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

    def get_authorization_from_code(self, *args, **kwargs):
        return {
            'access_token': DUMMY_CALENDAR_ACCESS_TOKEN,
            'refresh_token': DUMMY_CALENDAR_REFRESH_TOKEN,
            'token_expiration': f'{datetime.now(tz=pytz.utc):%Y-%m-%d %H:%M:%S}',
        }

    def create_calendar(self, *args, **kwargs):
        return {'calendar': DUMMY_CALENDAR}

    def upsert_event(self, *args, **kwargs):
        return True

    def create_notification_channel(self, *args, **kwargs):
        return True

    def delete_event(self, *args, **kwargs):
        return True

    def delete_external_event(self, *args, **kwargs):
        return True

    def auth(self, *args, **kwargs):
        return self.Auth(*args, **kwargs)

    def list_profiles(self, *args, **kwargs):
        profile = {
            'provider_name': DUMMY_CALENDAR_PROVIDER_NAME,
            'profile_connected': True,
            'profile_id': DUMMY_CALENDAR_PROFILE_ID,
            'provider_service': 'google',
        }

        return [profile]

    def elevated_permissions(self, *args, **kwargs):
        return {'url': CRONOFY_AUTH_LINK}

    def hmac_valid(self, *args, **kwargs):
        hmac_sha256 = args[0]
        body = args[1]

        return all([hmac_sha256, body])
