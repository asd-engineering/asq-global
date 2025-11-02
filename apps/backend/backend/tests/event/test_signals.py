"""
backend.tests.event.test_signals
"""

from datetime import datetime, timedelta

import pytest

from backend.apps.account.extractors.protocols import (
    ExtractedAccountIdProtocol,
)
from backend.apps.base.protocols import GraphOutroProtocol, OutroProtocol
from backend.apps.booking.models import BookingModel
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.event.models import EventNotification, EventModel
from backend.apps.event.signals.cleared_all_notifications import (
    ClearedAllNotifications,
)
from backend.apps.event.signals.day_overview_listed import DayOverviewListed
from backend.apps.event.signals.deleted_notification import (
    DeletedNotificationSignal,
)
from backend.apps.event.signals.listed import Listed, ListedSystemEvents
from backend.apps.event.signals.read import Read
from backend.apps.event.signals.unread_notification_signal import (
    UnreadNotificationSignal,
)
from backend.apps.event.stores.protocols import (
    EventNotificationsProtocol,
    EventNotificationProtocol,
    DayOverviewProtocol,
    TaskQueueProtocol,
    EventsProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    _event_notification_record = {
        'event_notification_id': 1,
        'account_id': 1,
        'venue_id': 1,
        'booking_id': 1,
        'event_name': 'booking_expired',
        'event_type': 'NOTIFICATION',
        'event_status': 'EXPIRED',
        'is_read': False,
        'is_deleted': True,
    }
    _booking_record = {
        'booking_id': 6,
        'venue_id': None,
        'space_id': 6,
        'week_number': 1,
        'day_number': 1,
        'slot_start': datetime.now(),
        'slot_end': datetime.now(),
        'space_configuration_id': 1,
        'attendees': 12,
        'reservation_time': 30,
        'is_afterpay_requested': False,
        'order_cancellation_time': None,
        'ts_reservation_end': datetime.now() + timedelta(days=1),
        'is_reservation_extended': False,
        'meeting_name': None,
        'meeting_description': None,
        'booking_status': BookingStatusTypes.PENDING,
        'booking_type': BookingTypes.OFFER,
        'offer_validity_time': None,
        'is_visible': True,
    }

    async def _get_all_vendor_notifications_protocol(self, conn):
        notification = EventNotification(**self._event_notification_record)
        return EventNotificationsProtocol(event_notifications=[notification])

    async def _get_deleted_notification_protocol(self, conn):
        notification = EventNotification(**self._event_notification_record)
        return EventNotificationProtocol(event_notification=notification)

    async def _get_day_overview_protocol(self, conn):
        booking = BookingModel(**self._booking_record)
        return DayOverviewProtocol(bookings=[booking])

    @staticmethod
    async def _get_task_queue_protocol(conn):
        return TaskQueueProtocol(is_updated=True)

    @staticmethod
    async def _get_extracted_account_protocol(conn):
        account_id = await conn.fetchval(
            """
            select account_id from account order by random() limit 1;
            """
        )
        return ExtractedAccountIdProtocol(account_id=account_id)

    @staticmethod
    async def _get_events_protocol(conn):
        events = await conn.fetch(
            """
            select * from "event" limit 5;
            """
        )
        return EventsProtocol(events=[EventModel(**event) for event in events])

    @pytest.mark.parametrize(
        'signal_class,protocol_func,output_protocol_class',
        [
            (
                Listed,
                '_get_all_vendor_notifications_protocol',
                GraphOutroProtocol,
            ),
            (
                DeletedNotificationSignal,
                '_get_deleted_notification_protocol',
                GraphOutroProtocol,
            ),
            (
                DayOverviewListed,
                '_get_day_overview_protocol',
                GraphOutroProtocol,
            ),
            (
                UnreadNotificationSignal,
                '_get_extracted_account_protocol',
                GraphOutroProtocol,
            ),
            (
                ClearedAllNotifications,
                '_get_all_vendor_notifications_protocol',
                GraphOutroProtocol,
            ),
            (
                Read,
                '_get_task_queue_protocol',
                OutroProtocol,
            ),
            (
                ListedSystemEvents,
                '_get_events_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self,
        signal_class,
        protocol_func,
        db_protocol_rollback,  # conftest fixture
        output_protocol_class,
    ):
        conn = db_protocol_rollback.connection
        signal_ = signal_class()

        input_protocol = await getattr(self, protocol_func)(conn)
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, output_protocol_class)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
