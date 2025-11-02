"""
backend.tests.calendar.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol, OutroProtocol
from backend.apps.calendar.models import CalendarDataModel
from backend.apps.calendar.signals.calendar_data_listed import (
    CalendarDataListed,
)
from backend.apps.calendar.signals.created import CreatedAuthCodeLinkSignal
from backend.apps.calendar.signals.synchronized import (
    SynchronizedNewCalendarSignal,
    SynchronizedExistingCalendarSignal,
)
from backend.apps.calendar.signals.unlinked import Unlinked
from backend.apps.calendar.signals.updated import Updated
from backend.apps.calendar.stores.protocols import (
    AuthCodeLinkProtocol,
    CalendarEventsProtocol,
    CalendarProtocol,
    SpacesCalendarDataProtocol,
    WebhookPayloadProtocol,
)
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.tests.calendar_client_mock import DUMMY_CALENDAR


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_auth_code_link_protocol():
        return AuthCodeLinkProtocol(
            auth_code_link=(
                'https://app-de.cronofy.com/oauth/authorize?response_type=code&client_id='
                'lY9U1TS4aMTq5ZmxVZcsaoGDwK8wlN1q&redirect_uri=https%3A%2F%2Fdev.asq.global&scope='
                'read_write&state=ASQGlobal&provider_name=&avoid_linking=False'
            )
        )

    @staticmethod
    def _get_calendar_protocol():
        return CalendarProtocol(calendar=DUMMY_CALENDAR)

    @staticmethod
    def _get_spaces_calendar_data_protocol():
        data = {
            'day': '2022-11-03',
            'is_in_current_week': False,
            'is_in_another_month': False,
            'is_today': False,
            'is_day_partially_closed': False,
            'is_day_fully_closed': False,
            'space_bookings': None,
            'space_availability': None,
            'is_venue_working_day': False,
        }
        return SpacesCalendarDataProtocol(
            calendar_data=[CalendarDataModel.model_validate(data)]
        )

    @staticmethod
    def _get_calendar_events_protocol():
        return CalendarEventsProtocol(calendar_events=[])

    @staticmethod
    def _get_webhook_payload_protocol():
        return WebhookPayloadProtocol(calendar_events=[], is_saved=False)

    @staticmethod
    def _get_spaces_availability_protocol():
        return SpacesAvailabilityProtocol(spaces_availability=[])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                CreatedAuthCodeLinkSignal,
                '_get_auth_code_link_protocol',
                GraphOutroProtocol,
            ),
            (
                SynchronizedNewCalendarSignal,
                '_get_calendar_events_protocol',
                GraphOutroProtocol,
            ),
            (
                SynchronizedExistingCalendarSignal,
                '_get_calendar_protocol',
                GraphOutroProtocol,
            ),
            (
                Unlinked,
                '_get_calendar_protocol',
                GraphOutroProtocol,
            ),
            (Updated, '_get_spaces_availability_protocol', OutroProtocol),
            (
                CalendarDataListed,
                '_get_spaces_calendar_data_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == Updated:
            calendar_events_protocol = self._get_calendar_events_protocol()
            signal_.input(calendar_events_protocol)
            assert not signal_.is_active()

            webhook_payload_protocol = self._get_webhook_payload_protocol()
            signal_.input(webhook_payload_protocol)
            assert not signal_.is_active()
        elif signal_class == SynchronizedNewCalendarSignal:
            calendar_protocol = self._get_calendar_protocol()
            signal_.input(calendar_protocol)
            assert not signal_.is_active()
        elif signal_class == Unlinked:
            spaces_availability_protocol = SpacesAvailabilityProtocol(
                spaces_availability=[]
            )
            signal_.input(spaces_availability_protocol)
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
