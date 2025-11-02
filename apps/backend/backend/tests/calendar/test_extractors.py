"""
backend.tests.calendar.test_extractors
"""

import json
from datetime import datetime

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pycronofy import Client

from backend.apps.account.extractors.extracted_account import (
    ExtractedNotificationAccount,
)
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.calendar.extractors.extracted_calendar_data import (
    ExtractedCalendarData,
)
from backend.apps.calendar.extractors.extracted_calendar_fields import (
    ExtractedCalendarRequestFields,
)
from backend.apps.calendar.extractors.extracted_notification_details import (
    ExtractedNotificationDetails,
)
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
    ExtractedNotificationDetailsProtocol,
    ExtractedCalendarDataProtocol,
)
from backend.apps.calendar.types import (
    CalendarProviderType,
    CalendarNotificationType,
)
from backend.tests.calendar_client_mock import (
    DUMMY_CALENDAR_ID,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedCalendarRequestFields:
    @staticmethod
    def _get_intro_protocol(has_input_field, is_empty):
        req = make_mocked_request('POST', '/')

        if is_empty:
            return GraphIntroProtocol(
                request=req, context=GraphQLRequestContext({})
            )

        if has_input_field:
            req['input'] = {
                'redirect_url': 'https://dev.asq.global',
                'provider_name': CalendarProviderType.GOOGLE.value,
                'state_token': '26486rwfgsgfsjgf',
                'calendar_id': DUMMY_CALENDAR_ID,
                'has_rollback_selected': False,
            }
        else:
            req['auth_code'] = 'afgh_fmjksh6iufuaoaiu776aaa'
            req['redirect_url'] = 'https://dev.asq.global'
            req['space_id'] = 75
            req['provider_name'] = CalendarProviderType.GOOGLE.value
            req['state_token'] = '26486rwfgsgfsjgf'
            req['calendar_id'] = DUMMY_CALENDAR_ID
            req['has_rollback_selected'] = False
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'has_input_field,is_empty',
        [(True, False), (False, False), (False, True)],
    )
    async def test_extracted_calendar_request_fields(
        self, has_input_field, is_empty
    ):
        extractor = ExtractedCalendarRequestFields()

        intro_protocol = self._get_intro_protocol(has_input_field, is_empty)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedCalendarRequestFieldsProtocol)

        assert bool(result.calendar_request_fields.redirect_url) != is_empty

        if not has_input_field and not is_empty:
            assert result.calendar_request_fields.space_id
            assert result.calendar_request_fields.auth_code
            assert result.calendar_request_fields.provider_name
            assert result.calendar_request_fields.state_token
            assert result.calendar_request_fields.calendar_id
            assert not result.calendar_request_fields.has_rollback_selected


@pytest.mark.asyncio
class TestExtractedNotificationDetails:
    @staticmethod
    def _get_post_intro_protocol(test_case):
        if test_case == 'intro_get_request':
            req = make_mocked_request('GET', '/')
            return IntroProtocol(request=req)

        headers = (
            {
                'Cronofy-Hmac-Sha256': 'wcbA0PMNtFtHKQYDv+pkuuM9dvID9Km2+WvDVNieZew=',
            }
            if test_case != 'post_request_no_hmac_header'
            else {}
        )
        req = make_mocked_request('POST', '/', headers=headers)

        request_body = {
            'notification': {
                'type': 'change',
                'changes_since': f'{datetime.now():%Y-%m-%d %H:%M:%S}',
            },
            'channel': {
                'channel_id': 'cal_YDYVaIqNCQBf8H9S_xMZkM3kxxJ5ECoQJespuTA',
                'callback_url': 'https://backend.dev.asq.global/calendar/notification/2140/',
                'filters': {},
                'scheduling_conversations': {},
            },
        }

        def json_():
            return request_body

        def text_():
            return json.dumps(request_body)

        req.json = make_mocked_coro(json_())
        req.text = (
            make_mocked_coro(text_())
            if test_case != 'post_request_no_body'
            else ''
        )
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_post_request', not_raises(Exception)),
            ('intro_get_request', pytest.raises(JsonBadRequest)),
            ('post_request_no_hmac_header', pytest.raises(JsonBadRequest)),
            ('post_request_no_body', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_notification_details(
        self, test_case, expected_error, monkeypatch
    ):
        def _hmac_valid(*args, **kwargs):
            hmac_sha256 = args[0]
            body = args[1]

            return all([hmac_sha256, body])

        monkeypatch.setattr(
            Client,
            'hmac_valid',
            _hmac_valid,
            raising=False,
        )

        extractor = ExtractedNotificationDetails()

        intro_protocol = self._get_post_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedNotificationDetailsProtocol)

            assert result.notification_details.notification.type
            assert result.notification_details.notification.changes_since
            assert result.notification_details.channel.callback_url
            assert result.notification_details.channel.channel_id
            assert result.notification_details.channel.filters is not None
            assert (
                result.notification_details.channel.scheduling_conversations
                is not None
            )


@pytest.mark.asyncio
class TestExtractedCalendarData:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'has_all':
            req['week'] = 1
            req['months'] = [datetime.now().month]
            req['year'] = datetime.now().year
        elif test_case == 'has_only_months':
            req['months'] = [datetime.now().month]
        elif test_case == 'incorrect_month_number':
            req['months'] = [1, 13]
        elif test_case == 'has_only_week':
            req['week'] = 1
        elif test_case == 'incorrect_week_number':
            req['week'] = 55
        elif test_case == 'has_only_year':
            req['year'] = datetime.now().year
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_all', not_raises(Exception)),
            ('has_only_months', not_raises(Exception)),
            ('has_only_week', not_raises(Exception)),
            ('has_only_year', not_raises(Exception)),
            ('has_nothing', not_raises(Exception)),
            ('incorrect_week_number', pytest.raises(ValueError)),
            ('incorrect_month_number', pytest.raises(ValueError)),
        ],
    )
    async def test_extracted_calendar_data(self, test_case, expected_error):
        extractor = ExtractedCalendarData()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCalendarDataProtocol)

            assert result.year
            assert bool(result.months) == (
                test_case in ('has_all', 'has_only_months')
            )
            assert bool(result.week) == (
                test_case in ('has_all', 'has_only_week')
            )


@pytest.mark.asyncio
class TestExtractedNotificationAccount:
    @staticmethod
    def _get_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'has_all':
            req['week'] = 1
            req['months'] = [datetime.now().month]
            req['year'] = datetime.now().year
        elif test_case == 'has_only_months':
            req['months'] = [datetime.now().month]
        elif test_case == 'incorrect_month_number':
            req['months'] = [1, 13]
        elif test_case == 'has_only_week':
            req['week'] = 1
        elif test_case == 'incorrect_week_number':
            req['week'] = 55
        elif test_case == 'has_only_year':
            req['year'] = datetime.now().year
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    async def test_extracted_notification_account(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        account_id = account_protocol.account.account_id
        extractor = ExtractedNotificationAccount()

        extractor.input(db_protocol_rollback)
        assert not extractor.is_active()

        extracted_notification_details_protocol = ExtractedNotificationDetailsProtocol(
            notification_details={
                'notification': {
                    'type': CalendarNotificationType.CHANGE,
                    'changes_since': f'{datetime.now():%Y-%m-%d %H:%M:%S}',
                },
                'channel': {
                    'channel_id': 'cal_YDYVaIqNCQBf8H9S_xMZkM3kxxJ5ECoQJespuTA',
                    'callback_url': f'https://backend.dev.asq.global/calendar/notification/{account_id}/',
                    'filters': {},
                    'scheduling_conversations': {},
                },
            }
        )
        extractor.input(extracted_notification_details_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, AccountProtocol)
        assert result.account.account_id == account_id
