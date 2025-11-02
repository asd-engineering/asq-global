"""
backend.tests.booking.test_subscriptions
"""

import pytest

from backend.apps.booking.models import BookingModel
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestWaitForBookingStatus(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/booking/queries/wait_for_booking_status.gql'

    @staticmethod
    async def _get_booking(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            booking = await conn.fetchrow(
                """
                select      b.*
                from        booking b
                join        "order" o on b.booking_id = o.booking_id
                join        order_item oi on o.order_id = oi.order_id
                where       b.booking_status = 'PENDING'
                order by    random()
                limit       1;
                """
            )
        assert booking is not None
        booking = BookingModel(**booking)
        assert booking.booking_status == BookingStatusTypes.PENDING
        return booking

    @pytest.mark.parametrize(
        'is_real_booking',
        [
            # Existing booking ID
            True,
            # Non-existent booking ID
            False,
        ],
    )
    async def test_booking_subscription(
        self,
        is_real_booking,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        global_subscription_state,  # conftest fixture
    ):
        if is_real_booking:
            booking = await self._get_booking(db_connected_protocol)
            booking_id = booking.booking_id
            booking_status = booking.booking_status  # PENDING
        else:
            booking_id = 999999
            booking_status = None

        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        variables = {
            'booking_id': booking_id,
        }

        async_generator = ttftt_engine.subscribe(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        # set a counter for generator iterations
        i = 0

        async for result in async_generator:
            if is_real_booking:
                assert (
                    result['data']['wait_for_booking_status']['booking_id']
                    == booking_id
                )
                assert (
                    result['data']['wait_for_booking_status']['booking_status']
                    == booking_status
                )
            else:
                assert not result['data']['wait_for_booking_status']

            if i == 1:
                # stop the generator as we need to check one of the next result to have
                # the booking object with the new status set, endless iterator can be closed
                await async_generator.aclose()

            # execute booking status update only one time at the first iteration
            if not i and is_real_booking:
                booking_status = BookingStatusTypes.PAID.value

                async with db_connected_protocol.connection.acquire() as conn:
                    updated_status = await conn.fetchval(
                        """
                        update  booking
                        set     booking_status = $1::bookingstatuses
                        where   booking_id = $2
                        returning booking_status;
                        """,
                        booking_status,
                        booking_id,
                    )
                    assert updated_status == BookingStatusTypes.PAID.value
                    global_subscription_state.bookings[booking_id][
                        'booking_status'
                    ] = BookingStatusTypes.PAID.value

            # increment the counter
            i += 1
