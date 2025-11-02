"""
backend.tests.coupon.test_triggers
"""

import pytest

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes


@pytest.mark.asyncio
class TestIncrementCouponUsage:
    @pytest.mark.parametrize(
        'test_case',
        [
            'times_used_incremented',
            'times_used_not_incremented',
        ],
    )
    async def test_increment_coupon_usage(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        coupon = await conn.fetchrow(
            """
            select * from coupon order by random() limit 1;
            """
        )
        assert coupon
        assert coupon['times_applied'] == 0
        assert coupon['times_used'] == 0

        rel_account_coupon = await conn.fetchrow(
            """
            insert into rel_account_coupon(account_id, coupon_id, is_used)
            select  a.account_id, $1, true
            from    account a
            where   a.account_state = 'BOOKER'::accountstates
            returning *;
            """,
            coupon['coupon_id'],
        )
        assert rel_account_coupon

        await conn.execute(
            """
            update rel_account_coupon rac
            set    times_used = rac.times_used + $2::int
            where  rac.rel_account_coupon_id = $1;
            """,
            rel_account_coupon['rel_account_coupon_id'],
            1 if test_case == 'times_used_incremented' else 0,
        )

        updated_coupon = await conn.fetchrow(
            """
            select * from coupon where coupon_id = $1;
            """,
            coupon['coupon_id'],
        )
        assert updated_coupon
        assert updated_coupon['times_used'] == coupon['times_used'] + (
            1 if test_case == 'times_used_incremented' else 0
        )


@pytest.mark.asyncio
class TestDeleteRelAccountCoupon:
    async def test_rel_account_coupon_deleted(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        coupon = await conn.fetchrow(
            """
            select * from coupon order by random() limit 1;
            """
        )
        assert coupon
        assert coupon['times_applied'] == 0
        assert coupon['times_used'] == 0

        await conn.execute(
            """
            update  coupon c
            set     times_used = 1
            ,       times_applied = 1
            where   c.coupon_id = $1;
            """,
            coupon['coupon_id'],
        )

        rel_account_coupon = await conn.fetchrow(
            """
            insert into rel_account_coupon(account_id, coupon_id, is_used)
            select  a.account_id, $1, true
            from    account a
            where   a.account_state = 'BOOKER'::accountstates
            returning *;
            """,
            coupon['coupon_id'],
        )
        assert rel_account_coupon

        await conn.execute(
            """
            delete from rel_account_coupon rac where rac.rel_account_coupon_id = $1;
            """,
            rel_account_coupon['rel_account_coupon_id'],
        )

        updated_coupon = await conn.fetchrow(
            """
            select * from coupon where coupon_id = $1;
            """,
            coupon['coupon_id'],
        )
        assert updated_coupon
        assert updated_coupon['times_applied'] == 0


@pytest.mark.asyncio
class TestBookingWithCouponExpired:
    @staticmethod
    async def _get_coupon(conn, coupon_id):
        return await conn.fetchrow(
            """
            select * from coupon where coupon_id = $1;
            """,
            coupon_id,
        )

    async def _get_booking(self, conn, test_case):
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_status = 'PENDING'::bookingstatuses
            and     o.order_status = 'PENDING'::orderstatuses
            and     o.order_state = 'PAYMENT_PENDING'::orderstates
            order by random()
            limit 1;
            """
        )
        assert booking

        coupon = await conn.fetchrow(
            """
            select  c.*
            from    coupon c
            order by random()
            limit 1;
            """
        )
        assert coupon

        if test_case in (
            'booking_with_coupon_expired',
            'coupon_is_already_used',
            'coupon_is_applied_by_another_user',
        ):
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'coupon', row_to_json(c.*)
                        )
                from    coupon c
                where   b.booking_id = $1
                and     c.coupon_id = $2;
                """,
                booking['booking_id'],
                coupon['coupon_id'],
            )

            await conn.execute(
                """
                update  coupon c
                set     times_applied = 1
                where   c.coupon_id = $1;
                """,
                coupon['coupon_id'],
            )

            rel_account_coupon = await conn.fetchrow(
                """
                insert into rel_account_coupon(account_id, coupon_id, is_used, times_used)
                select  a.account_id, $1, $3, 0
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $2
                returning *;
                """,
                coupon['coupon_id'],
                booking['booking_id'],
                test_case == 'coupon_is_already_used',
            )
            assert rel_account_coupon

            if test_case == 'coupon_is_applied_by_another_user':
                await conn.execute(
                    """
                    update  rel_account_coupon rac
                    set     account_id = (
                                select  a.account_id
                                from    account a
                                where   a.account_id <> $1
                                limit 1
                            )
                    where   rac.coupon_id = $2;
                    """,
                    rel_account_coupon['account_id'],
                    coupon['coupon_id'],
                )

            coupon = await self._get_coupon(conn, coupon['coupon_id'])
        return booking, coupon

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_with_coupon_expired',
            'booking_without_coupon_expired',
            'coupon_is_already_used',
            'coupon_is_applied_by_another_user',
        ],
    )
    async def test_booking_with_coupon_expired(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking, coupon = await self._get_booking(conn, test_case)
        assert bool(coupon['times_applied']) == (
            test_case
            in (
                'booking_with_coupon_expired',
                'coupon_is_already_used',
                'coupon_is_applied_by_another_user',
            )
        )

        # make booking expired
        await conn.execute(
            """
            update  booking b
            set     ts_reservation_end = now() - interval '1 hour'
            where   b.booking_id = $1;
            """,
            booking['booking_id'],
        )
        await conn.execute(
            """
            select * from booking_check_for_reservation_dl();
            """
        )

        updated_coupon = await self._get_coupon(conn, coupon['coupon_id'])
        assert bool(updated_coupon['times_applied']) == (
            test_case
            in ('coupon_is_already_used', 'coupon_is_applied_by_another_user')
        )

        if test_case not in (
            'coupon_is_already_used',
            'coupon_is_applied_by_another_user',
        ):
            assert not (
                await conn.fetch(
                    """
                    select * from rel_account_coupon where coupon_id = $1;
                    """,
                    coupon['coupon_id'],
                )
            )
        else:
            assert await conn.fetch(
                """
                    select * from rel_account_coupon where coupon_id = $1;
                    """,
                coupon['coupon_id'],
            )


@pytest.mark.asyncio
class TestBookingWithCouponCancelledByHost:
    @staticmethod
    async def _get_coupon(conn, coupon_id):
        return await conn.fetchrow(
            """
            select * from coupon where coupon_id = $1;
            """,
            coupon_id,
        )

    async def _get_booking(self, conn, test_case):
        booking_status = BookingStatusTypes.PENDING.value
        order_status = OrderStatusTypes.PENDING.value
        order_state = OrderStateTypes.HOST_APPROVAL.value

        if test_case == 'paid_booking_with_coupon_cancelled':
            booking_status = BookingStatusTypes.PAID.value
            order_status = OrderStatusTypes.PAID.value
            order_state = OrderStateTypes.PAID.value

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_status = $1
            and     b.booking_type = 'REQUEST'::bookingtypes
            and     o.order_status = $2
            and     o.order_state = $3
            order by random()
            limit 1;
            """,
            booking_status,
            order_status,
            order_state,
        )
        assert booking

        coupon = await conn.fetchrow(
            """
            select  c.*
            from    coupon c
            order by random()
            limit 1;
            """
        )
        assert coupon

        await conn.execute(
            """
            update  booking b
            set     booking_meta = jsonb_build_object(
                        'coupon', row_to_json(c.*)
                    )
            from    coupon c
            where   b.booking_id = $1
            and     c.coupon_id = $2;
            """,
            booking['booking_id'],
            coupon['coupon_id'],
        )

        await conn.execute(
            """
            update  coupon c
            set     times_applied = 1
            ,       times_used = $2
            where   c.coupon_id = $1;
            """,
            coupon['coupon_id'],
            test_case == 'paid_booking_with_coupon_cancelled',
        )

        rel_account_coupon = await conn.fetchrow(
            """
            insert into rel_account_coupon(account_id, coupon_id, is_used, times_used)
            select  a.account_id, $1, $3, $4
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
            join    booking b on rba.booking_id = b.booking_id
            where   b.booking_id = $2
            returning *;
            """,
            coupon['coupon_id'],
            booking['booking_id'],
            test_case == 'paid_booking_with_coupon_cancelled',
            0 if test_case == 'booking_request_with_coupon_cancelled' else 1,
        )
        assert rel_account_coupon

        coupon = await self._get_coupon(conn, coupon['coupon_id'])
        return booking, coupon

    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_request_with_coupon_cancelled',
            'paid_booking_with_coupon_cancelled',
        ],
    )
    async def test_booking_with_coupon_cancelled_by_host(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking, coupon = await self._get_booking(conn, test_case)
        assert coupon['times_applied'] == 1

        # make booking cancelled by host
        await conn.execute(
            """
            update  "order" o
            set     order_state = 'CLOSED_BY_HOST'::orderstates
            where   o.booking_id = $1;
            """,
            booking['booking_id'],
        )

        updated_coupon = await self._get_coupon(conn, coupon['coupon_id'])
        assert bool(updated_coupon['times_applied']) == (
            test_case == 'paid_booking_with_coupon_cancelled'
        )

        assert (
            bool(
                await conn.fetch(
                    """
                    select * from rel_account_coupon where coupon_id = $1;
                    """,
                    coupon['coupon_id'],
                )
            )
            == (test_case == 'paid_booking_with_coupon_cancelled')
        )
