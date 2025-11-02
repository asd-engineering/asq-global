"""
backend.tests.booking_history.test_resolvers
"""

import pytest

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestSpecificBooking(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking_history/queries/specific_booking.gql'

    @staticmethod
    async def _get_booking_hash(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking_hash = await conn.fetchval(
                """
                select  b.booking_hash
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                where   b.booking_status = 'PENDING'::bookingstatuses
                and     o.order_state != 'PAYOUT_PENDING'::orderstates
                and     b.is_deleted is false
                order   by random()
                limit   1;
                """
            )

            await conn.execute(
                """
                update  booking
                set     booking_status = 'PAID'::bookingstatuses
                where   booking_hash = $1;
                """,
                booking_hash,
            )
            assert booking_hash
        return booking_hash

    async def test_specific_booking_history_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        booking_hash = await self._get_booking_hash(db_connected_protocol)
        variables = {'booking_hash': booking_hash}

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        assert result['data']['specific_booking_by_hash'] is not None
        assert result['data']['specific_booking_by_hash']['booking_history']
        assert (
            result['data']['specific_booking_by_hash']['booking_history'][0][
                'booking_status'
            ]
            == BookingStatusTypes.PAID.value
        )
        assert result['data']['specific_booking_by_hash']['booking_history'][
            0
        ]['ts_created']
