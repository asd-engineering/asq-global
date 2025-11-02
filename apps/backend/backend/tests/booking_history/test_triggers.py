"""
backend.tests.booking_history.test_triggers
"""

import pytest

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.tests.conftest import truncate_table


@pytest.mark.asyncio
class TestBookingHistoryInsertedTriggers:
    @staticmethod
    async def _get_history(conn):
        return await conn.fetch(
            """
            select	*
            from	booking_history
            order	by ts_created desc;
            """
        )

    async def test_booking_history_inserted_triggers(
        self,
        db_protocol_rollback,  # conftest
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'booking_history')

        # random booking ID
        booking = await conn.fetchrow(
            """
            select	b.booking_id, b.booking_status, o.order_status, o.order_state
            from	booking b
            join	"order" o on b.booking_id = o.booking_id
            where	b.booking_status = 'PENDING'::bookingstatuses
            and		o.order_status = 'PENDING'::orderstatuses
            order	by random()
            limit	1;
            """
        )
        assert booking

        # Update booking status
        await conn.execute(
            """
            update	booking b
            set		booking_status = $2::bookingstatuses
            where	b.booking_id = $1;
            """,
            booking['booking_id'],
            BookingStatusTypes.PAID.value,
        )

        # Check booking history
        history = await self._get_history(conn)
        assert len(history) == 1
        assert history[0]['booking_id'] == booking['booking_id']
        assert history[0]['booking_status'] == BookingStatusTypes.PAID.value

        # Update order status
        await conn.execute(
            """
            update	"order" o
            set		order_status = $2::orderstatuses
            where	o.booking_id = $1;
            """,
            booking['booking_id'],
            OrderStatusTypes.PAID.value,
        )
        history = await self._get_history(conn)
        assert len(history) == 2
        assert history[1]['booking_id'] == booking['booking_id']
        assert history[1]['booking_status'] == BookingStatusTypes.PAID.value
        assert history[1]['order_status'] == OrderStatusTypes.PAID.value

        # Update order state
        await conn.execute(
            """
            update	"order" o
            set		order_state = $2::orderstates
            where	o.booking_id = $1;
            """,
            booking['booking_id'],
            OrderStateTypes.PAYOUT_COMPLETED.value,
        )
        history = await self._get_history(conn)
        assert len(history) == 3
        assert history[2]['booking_id'] == booking['booking_id']
        assert history[2]['booking_status'] == BookingStatusTypes.PAID.value
        assert history[2]['order_status'] == OrderStatusTypes.PAID.value
        assert (
            history[2]['order_state'] == OrderStateTypes.PAYOUT_COMPLETED.value
        )
