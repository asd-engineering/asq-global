"""
backend.tests.booking.test_triggers
"""

import pytest

from backend.tests.conftest import truncate_table
from backend.tests.event.test_notification_triggers import (
    get_notifications,
)


@pytest.mark.asyncio
class TestBookingNotificationsRemoved:
    async def test_booking_notifications_removed(
        self,
        db_protocol_rollback,  # conftest
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'event_notification')

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            where   is_deleted is false
            order by random()
            limit   1;
            """
        )
        assert booking
        booking_id = booking['booking_id']

        # insert event notification for the guest (must be removed after the trigger execution)
        await conn.execute(
            """
            insert into event_notification(
                account_id, venue_id, space_id, booking_id, event_type, event_status, event_name
            )
            select  a.account_id
            ,       v.venue_id
            ,       s.space_id
            ,       $1
            ,       'ACTION'::eventtypes
            ,       'ACTIVE'::eventstatuses
            ,       'booking_unpaid'::eventnames
            from    booking b
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            join    account a on rba.account_id = a.account_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )

        # run the trigger
        await conn.execute(
            """
            update  booking b
            set     is_deleted = true
            where   b.booking_id = $1;
            """,
            booking_id,
        )

        # check previous notifications are removed
        notifications = await get_notifications(conn)
        for notification in notifications:
            assert notification['is_deleted']
