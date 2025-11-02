"""
backend.tests.booking_history.test_stores
"""

import pytest

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking_history.stores.protocols import (
    BookingHistoryProtocol,
)
from backend.apps.booking_history.stores.specific_booking_history import (
    SpecificBookingHistory,
)
from backend.tests.conftest import truncate_table


@pytest.mark.asyncio
class TestSpecificBookingHistory:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_status = 'PENDING'::bookingstatuses
            and     o.order_state != 'PAYOUT_PENDING'::orderstates
            order   by random()
            limit   1;
            """
        )
        assert booking_id

        if test_case == 'booking_has_no_history':
            await truncate_table(conn, 'booking_history')
            return ExtractedBookingIdProtocol(booking_id=booking_id)

        await conn.execute(
            """
            update  booking
            set     booking_status = 'PAID'::bookingstatuses
            where   booking_id = $1;
            """,
            booking_id,
        )

        await conn.execute(
            """
            update  "order"
            set     order_status = 'PAID'::orderstatuses
            where   booking_id = $1;
            """,
            booking_id,
        )

        await conn.execute(
            """
            update  "order"
            set     order_state = 'PAYOUT_PENDING'::orderstates
            where   booking_id = $1;
            """,
            booking_id,
        )

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_has_history',
            'booking_has_no_history',
        ],
    )
    async def test_specific_booking_history(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificBookingHistory()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, BookingHistoryProtocol)
        assert bool(result.booking_history) == (
            test_case in ('booking_has_history',)
        )
        if test_case == 'booking_has_history':
            assert len(result.booking_history) == 3
