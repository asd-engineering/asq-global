"""
backend.tests.booking.test_cron_jobs
"""

import datetime
import enum

import pytest

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.event.types import EventNames
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.types import OrderItemStatuses
from backend.tests.conftest import truncate_table
from backend.tests.event.test_notification_triggers import (
    make_prospect_booking,
    get_tasks,
    disable_notification,
)


class CronJobTestCase(enum.Enum):
    # TestCheckForOfferValidity cases
    OFFER_DEADLINE_RUNS_OUT = enum.auto()
    OFFER_DEADLINE_STILL_ACTIVE = enum.auto()
    OFFER_EXPIRATION_FOR_OTHER_STATUS = enum.auto()
    # TestForCustomerApprovalDeadline cases
    CUSTOMER_PENDING_REQUEST_RUNS_OUT = enum.auto()
    CUSTOMER_PENDING_REQUEST_STILL_ACTIVE = enum.auto()
    CUSTOMER_EXPIRATION_FOR_OTHER_STATUS = enum.auto()


@pytest.mark.asyncio
@pytest.mark.skip(reason='Not implemented yet')
class TestCheckForOfferValidity:
    @pytest.mark.parametrize(
        'test_case',
        [
            CronJobTestCase.OFFER_DEADLINE_RUNS_OUT,
            CronJobTestCase.OFFER_DEADLINE_STILL_ACTIVE,
            CronJobTestCase.OFFER_EXPIRATION_FOR_OTHER_STATUS,
        ],
    )
    async def test_check_for_offer_validity(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        order_status = (
            OrderStatusTypes.PENDING.value
            if test_case
            in (
                CronJobTestCase.OFFER_DEADLINE_RUNS_OUT,
                CronJobTestCase.OFFER_DEADLINE_STILL_ACTIVE,
            )
            else OrderStatusTypes.PAID.value
        )

        # get booking
        booking = await conn.fetchrow(
            """
            with selected_booking as (
                select  b.*
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                where   o.order_status = $1::orderstatuses
                order by random()
                limit   1
            )
            update  "order" o
            set     ts_offer_validity_dl = now() + interval '1 day'
            from    selected_booking b
            where   o.booking_id = b.booking_id
            returning b.*;
            """,
            order_status,
        )
        assert booking

        # delete all other bookings except the selected
        await conn.execute(
            """
            delete from booking where booking_id != $1;
            """,
            booking['booking_id'],
        )

        if test_case != CronJobTestCase.OFFER_DEADLINE_STILL_ACTIVE:
            # set order offer validity deadline to past to emulate the offer expires
            await conn.execute(
                """
                update  "order" o
                set     ts_offer_validity_dl = now() - interval '1 hour'
                where   o.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # shoot the cron job function
        await conn.execute(
            """
            select * from order_check_for_offer_validity_dl();
            """
        )

        new_booking = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status, oi.order_item_status
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking['booking_id'],
        )
        assert new_booking

        if test_case == CronJobTestCase.OFFER_DEADLINE_RUNS_OUT:
            # check the booking status was changed to EXPIRED
            assert (
                new_booking['booking_status']
                == BookingStatusTypes.EXPIRED.value
            )
            assert (
                new_booking['order_status'] == OrderStatusTypes.EXPIRED.value
            )
            assert (
                new_booking['order_item_status']
                == OrderItemStatuses.EXPIRED.value
            )
        else:
            # check booking status was not changed
            assert new_booking['booking_status'] == order_status
            assert new_booking['order_status'] == order_status
            assert new_booking['order_item_status'] == order_status


@pytest.mark.asyncio
@pytest.mark.skip(reason='Not implemented yet')
class TestForCustomerApprovalDeadline:
    @pytest.mark.parametrize(
        'test_case',
        [
            CronJobTestCase.CUSTOMER_PENDING_REQUEST_RUNS_OUT,
            CronJobTestCase.CUSTOMER_PENDING_REQUEST_STILL_ACTIVE,
            CronJobTestCase.CUSTOMER_EXPIRATION_FOR_OTHER_STATUS,
        ],
    )
    async def test_check_for_customer_approval_deadline(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        order_status = (
            OrderStatusTypes.PENDING.value
            if test_case
            in (
                CronJobTestCase.CUSTOMER_PENDING_REQUEST_RUNS_OUT,
                CronJobTestCase.CUSTOMER_PENDING_REQUEST_STILL_ACTIVE,
            )
            else OrderStatusTypes.PAID.value
        )

        # get booking
        booking = await conn.fetchrow(
            """
            with selected_booking as (
                select  b.*
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                join    order_item oi on b.booking_id = oi.booking_id
                where   o.order_status = $1::varchar::orderstatuses
                and     b.booking_status = $1::varchar::bookingstatuses
                order by random()
                limit   1
            )
            update  "order" o
            set     ts_customer_approval_dl = now() + interval '1 day'
            ,       order_state = 'CUSTOMER_APPROVAL'::orderstates
            from    selected_booking b
            where   o.booking_id = b.booking_id
            returning b.*;
            """,
            order_status,
        )
        assert booking
        assert booking['booking_status'] == order_status

        # delete all other bookings except the selected
        await conn.execute(
            """
            delete from booking where booking_id != $1;
            """,
            booking['booking_id'],
        )

        if test_case != CronJobTestCase.CUSTOMER_PENDING_REQUEST_STILL_ACTIVE:
            # set order customer approval deadline to past to emulate the guest didn't reply to the request change
            await conn.execute(
                """
                update  "order" o
                set     ts_customer_approval_dl = now() - interval '1 hour'
                where   o.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # shoot the cron job function
        await conn.execute(
            """
            select * from order_check_for_customer_approval_dl();
            """
        )

        new_booking = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status, oi.order_item_status
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking['booking_id'],
        )
        assert new_booking

        if test_case == CronJobTestCase.CUSTOMER_PENDING_REQUEST_RUNS_OUT:
            # check the booking status was changed to EXPIRED
            assert (
                new_booking['booking_status']
                == BookingStatusTypes.EXPIRED.value
            )
            assert (
                new_booking['order_status'] == OrderStatusTypes.EXPIRED.value
            )
            assert (
                new_booking['order_item_status']
                == OrderItemStatuses.EXPIRED.value
            )
        else:
            # check booking status was not changed
            assert new_booking['booking_status'] == order_status
            assert new_booking['order_status'] == order_status
            assert new_booking['order_item_status'] == order_status


@pytest.mark.asyncio
class TestCheckEventPassed:
    @staticmethod
    async def _verify_task_queue(conn, booking_id):
        assert (
            len(
                await conn.fetch(
                    """
                    select  1
                    from    task_queue tq
                    join    booking b on tq.payload -> 'order' -> 'booking' ->> 'booking_id' = $1
                    where   tq.event_name = 'payment_invoice';
                    """,
                    str(booking_id),
                )
            )
            == 1
        )

    @staticmethod
    async def _check_invoice(conn, order_id):
        assert await conn.fetchval(
            """
            select  1
            from    invoice i
            where   i.order_id = $1
            and     i.invoice_type = 'INVOICE'::invoicetypes
            """,
            order_id,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'paid_booking_passed',
            'other_booking_passed',
            'paid_booking_is_not_passed',
            'post_payment_booking_passed',
            'booking_passed_more_than_24_hours_ago',
        ],
    )
    async def test_check_event_passed(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking_status = (
            BookingStatusTypes.PAID.value
            if test_case
            in (
                'paid_booking_passed',
                'paid_booking_is_not_passed',
                'booking_passed_more_than_24_hours_ago',
            )
            else BookingStatusTypes.PENDING.value
        )
        order_state = (
            OrderStateTypes.PAID.value
            if test_case
            in (
                'paid_booking_passed',
                'paid_booking_is_not_passed',
                'booking_passed_more_than_24_hours_ago',
            )
            else OrderStateTypes.PAYMENT_PENDING.value
        )

        # get booking
        booking = await conn.fetchrow(
            """
            select  b.*, o.order_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_status = $1::bookingstatuses
            and     b.booking_end > now()
            and     o.order_status = $1::text::orderstatuses
            and     o.order_state = $2::orderstates
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """,
            booking_status,
            order_state,
        )
        assert booking

        # delete all other bookings except the selected
        await conn.execute(
            """
            delete from booking where booking_id != $1;
            """,
            booking['booking_id'],
        )

        if test_case != 'paid_booking_is_not_passed':
            # set booking slots to past to emulate booking event end
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() - interval '2 days 1 hour'
                ,       booking_end = now() - interval '2 days'
                where   booking_id = $1;
                """,
                booking['booking_id'],
            )

        if test_case == 'post_payment_booking_passed':
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   booking_id = $1;
                """,
                booking['booking_id'],
            )

        # run the cron job function manually
        await conn.execute(
            """
            select * from booking_check_event_passed();
            """
        )

        new_booking = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status, o.order_state, oi.order_item_status, o.ts_payment_expiration_dl
            ,       o.ts_order_dispute_dl
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking['booking_id'],
        )
        assert new_booking

        if test_case in (
            'paid_booking_passed',
            'booking_passed_more_than_24_hours_ago',
        ):
            assert (
                new_booking['booking_status']
                == BookingStatusTypes.PASSED.value
            )
            assert new_booking['order_status'] == OrderStatusTypes.PAID.value
            assert new_booking['order_state'] == OrderStateTypes.PAID.value
            assert (
                new_booking['order_item_status']
                == OrderItemStatuses.PAID.value
            )
            assert new_booking['ts_order_dispute_dl'] is not None

            await self._check_invoice(conn, booking['order_id'])
        elif test_case == 'post_payment_booking_passed':
            assert (
                new_booking['booking_status']
                == BookingStatusTypes.PASSED.value
            )
            assert new_booking['order_status'] == OrderStatusTypes.PASSED.value
            assert (
                new_booking['order_state']
                == OrderStateTypes.PAYMENT_PENDING.value
            )
            assert (
                new_booking['order_item_status']
                == OrderItemStatuses.PENDING.value
            )
            assert new_booking['ts_payment_expiration_dl'] is not None

            await self._check_invoice(conn, booking['order_id'])

            # check the post payment email task is created for the vendor
            await self._verify_task_queue(conn, booking['booking_id'])
        else:
            # check booking status was not changed
            assert new_booking['booking_status'] == booking_status
            assert new_booking['order_status'] == booking_status
            assert new_booking['order_item_status'] == booking_status

        if test_case == 'booking_passed_more_than_24_hours_ago':
            await conn.execute(
                """
                update  booking b
                set     booking_start = now() - interval '3 days 1 hour'
                ,       booking_end = now() - interval '3 days'
                where   booking_id = $1;
                """,
                booking['booking_id'],
            )

            await conn.execute(
                """
                insert into task_queue(event_name, payload)
                select  'proof_of_payment'
                ,       jsonb_build_object(
                            'order', jsonb_build_object(
                                'booking', jsonb_build_object(
                                    'booking_id', $1::int
                                )
                            )
                        );
                """,
                booking['booking_id'],
            )

            # run the cron job function manually again
            await conn.execute(
                """
                select * from booking_check_event_passed();
                """
            )

            # check the invoice email task is inserted for the guest
            await self._verify_task_queue(conn, booking['booking_id'])

            # run the cron job function manually again
            await conn.execute(
                """
                select * from booking_check_event_passed();
                """
            )

            # check the invoice email task is not inserted again
            await self._verify_task_queue(conn, booking['booking_id'])


@pytest.mark.asyncio
class TestCheckForReservations:
    @pytest.mark.parametrize(
        'test_case',
        [
            'has_pending_booking',
            'has_no_pending_bookings',
            'passed_booking_can_not_be_set_to_expired',
            'pending_booking_is_not_expired',
            'has_only_post_payment_bookings',
            'has_only_prospect_bookings',
            'change_request_reservation_expired',
        ],
    )
    async def test_check_for_reservations(
        self,
        db_protocol_rollback,  # conftest fixtures
        test_case,
    ):
        conn = db_protocol_rollback.connection

        booking_status = (
            BookingStatusTypes.PENDING.value
            if test_case
            in (
                'has_pending_booking',
                'pending_booking_is_not_expired',
                'has_only_post_payment_bookings',
                'has_only_prospect_bookings',
                'change_request_reservation_expired',
            )
            else BookingStatusTypes.PAID.value
        )

        # get booking
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_status = $1::bookingstatuses
            and     b.ts_reservation_end > now()
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """,
            booking_status,
        )
        assert booking

        if test_case == 'passed_booking_can_not_be_set_to_expired':
            # make the booking passed
            await conn.execute(
                """
                with updated_order_items as (
                    update      order_item oi
                    set         order_item_status = 'PAID'::orderitemstatuses
                    where       oi.booking_id = $1
                ),
                updated_order as (
                    update      "order" o
                    set         order_status = 'PAID'::orderstatuses
                    ,           order_state = 'PAID'::orderstates
                    where       o.booking_id = $1
                )
                update      booking b
                set         booking_status = 'PASSED'::bookingstatuses
                where       b.booking_id = $1;
                """,
                booking['booking_id'],
            )
        elif test_case == 'has_only_post_payment_bookings':
            # set post payment
            await conn.execute(
                """
                update      booking b
                set         is_afterpay_requested = true
                where       b.booking_id = $1;
                """,
                booking['booking_id'],
            )
        elif test_case == 'has_only_prospect_bookings':
            await make_prospect_booking(conn, booking['booking_id'])
            await conn.execute(
                """
                update  booking b
                set     booking_type = 'REQUEST'::bookingtypes
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )
            await conn.execute(
                """
                update  "order" o
                set     order_state = 'HOST_APPROVAL'::orderstates
                where   o.booking_id = $1;
                """,
                booking['booking_id'],
            )
        elif test_case == 'change_request_reservation_expired':
            await conn.execute(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != b.booking_id
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        if test_case != 'pending_booking_is_not_expired':
            # set booking reservation deadline to past date to emulate the expiration case
            await conn.execute(
                """
                update  booking b
                set     ts_reservation_end = now() - interval '1 minute'
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # start the cron job function
        await conn.execute(
            """
            select * from booking_check_for_reservation_dl();
            """
        )

        expired_booking = await conn.fetchrow(
            """
            select  b.booking_status, o.order_status,o.order_state, oi.order_item_status, b.is_deleted, b.origin_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            where   b.booking_id = $1
            limit   1;
            """,
            booking['booking_id'],
        )
        assert expired_booking

        if test_case in (
            'has_pending_booking',
            'has_only_prospect_bookings',
            'change_request_reservation_expired',
        ):
            # check the booking status was changed to EXPIRED
            assert (
                expired_booking['booking_status']
                == BookingStatusTypes.EXPIRED.value
            )
            assert (
                expired_booking['order_status']
                == OrderStatusTypes.EXPIRED.value
            )
            assert (
                expired_booking['order_item_status']
                == OrderItemStatuses.EXPIRED.value
            )
        elif test_case == 'passed_booking_can_not_be_set_to_expired':
            assert (
                expired_booking['booking_status']
                == BookingStatusTypes.PASSED.value
            )
            assert (
                expired_booking['order_status'] == OrderStatusTypes.PAID.value
            )
            assert (
                expired_booking['order_state'] == OrderStatusTypes.PAID.value
            )
            assert (
                expired_booking['order_item_status']
                == OrderItemStatuses.PAID.value
            )
        else:
            # check the booking status remained the same
            assert expired_booking['booking_status'] == booking_status
            assert expired_booking['order_status'] == booking_status
            assert expired_booking['order_item_status'] == booking_status

        assert expired_booking['is_deleted'] == (
            test_case == 'change_request_reservation_expired'
        )


@pytest.mark.asyncio
class TestCheckReservationReminder:
    @pytest.mark.parametrize(
        'test_case',
        [
            'reminder_condition_is_met',
            'account_notifications_disabled',
            'booking_status_is_not_valid',
            'order_state_is_not_valid',
            'reminder_has_been_already_sent',
            'reservation_time_is_less_than_48_hours',
            'more_than_1_day_before_the_reservation_expiration',
            'booking_is_post_payment',
        ],
    )
    async def test_check_for_reservation_reminder(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # clear `task_queue` table
        await truncate_table(conn, 'task_queue')

        # get booking
        booking_id = await conn.fetchval(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
            where   b.booking_status = 'PENDING'::bookingstatuses
            and     o.order_state = 'PAYMENT_PENDING'::orderstates
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """
        )
        assert booking_id

        if test_case in (
            'account_notifications_disabled',
            'booking_status_is_not_valid',
            'order_state_is_not_valid',
            'reminder_has_been_already_sent',
            'reminder_condition_is_met',
            'booking_is_post_payment',
        ):
            # make the booking reservation condition true:
            # -- reservation is longer than 48 hours;
            # -- there is less than 1 day before the reservation runs out
            await conn.execute(
                """
                update      booking b
                set         reservation_time = 4320 -- 72 hours = 3 days
                ,           ts_reservation_end = now() + interval '20 hours'
                ,           booking_start = now() + interval '1 day 20 hours'
                ,           booking_end = now() + interval '2 days'
                where       b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'reservation_time_is_less_than_48_hours':
            await conn.execute(
                """
                update      booking b
                set         reservation_time = 1440 -- 1 day
                ,           ts_reservation_end = now() + interval '1 day'
                ,           booking_start = now() + interval '1 day'
                ,           booking_end = now() + interval '1 day 1 hour'
                where       b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'more_than_1_day_before_the_reservation_expiration':
            await conn.execute(
                """
                update      booking b
                set         reservation_time = 4320 -- 3 days
                ,           ts_reservation_end = now() + interval '3 days'
                ,           booking_start = now() + interval '3 days 1 hour'
                ,           booking_end = now() + interval '3 days 2 hours'
                where       b.booking_id = $1;
                """,
                booking_id,
            )

        # delete all other bookings except the selected
        await conn.execute(
            """
            delete from booking where booking_id != $1;
            """,
            booking_id,
        )

        if test_case == 'account_notifications_disabled':
            # opt out from the event messages (reminder must not been sent)
            booker_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                join    rel_booking_account rba on a.account_id = rba.account_id
                join    booking b on rba.booking_id = b.booking_id
                where   b.booking_id = $1
                and     rba.relation_type = 'booker'::bookingaccountrelationtypes
                """,
                booking_id,
            )
            assert booker_id

            await disable_notification(
                conn, booker_id, 'booking_reservation_is_expiring'
            )
        elif test_case == 'booking_status_is_not_valid':
            # set booking status distinct from `PENDING` (reminder must not been sent)
            await conn.execute(
                """
                update  booking b
                set     booking_status = 'PAID'::bookingstatuses
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'order_state_is_not_valid':
            # set order state distinct from `PAYMENT_PENDING` (reminder must not been sent)
            await conn.execute(
                """
                update  "order" o
                set     order_state = 'HOST_APPROVAL'::orderstates
                where   o.booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'reminder_has_been_already_sent':
            # add task_queue record for the very same booking (reminder must not been sent)
            await conn.execute(
                """
                insert into task_queue(event_name, payload)
                select  'booking_reservation_is_expiring'
                ,       jsonb_build_object('booking_id', $1::int)
                """,
                booking_id,
            )
        elif test_case == 'booking_is_post_payment':
            # set post payment
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        # fire the cron job function
        await conn.execute(
            """
            select * from booking_check_for_reservation_dl();
            """
        )

        task_queue = await conn.fetch(
            """
            select * from task_queue;
            """
        )

        if test_case == 'reminder_has_been_already_sent':
            # no more task_queue records added
            assert len(task_queue) == 1
            payload = task_queue[0]['payload']
            assert booking_id == payload['booking_id']
            assert len(payload) == 1
        elif test_case == 'reminder_condition_is_met':
            # check the task_queue record is inserted
            assert len(task_queue) == 1
            payload = task_queue[0]['payload']
            assert booking_id == payload['booking_id']
            assert payload['email']
            assert payload['locale']
            assert payload['name']
            assert payload['utm_tags']
            assert payload['space_name']
            assert payload['venue_name']
            assert payload['email_token']
            assert payload['booking_date'] == await conn.fetchval(
                """
                select  to_char(b.booking_start at time zone get_timezone(), 'DD-MM-YYYY HH24:MI')
                from    booking b
                join    "space" s on b.space_id = s.space_id
                where   b.booking_id = $1;
                """,
                booking_id,
            )
            assert payload['reservation_deadline'] == await conn.fetchval(
                """
                select  to_char(b.ts_reservation_end at time zone get_timezone(), 'DD-MM-YYYY HH24:MI')
                from    booking b
                join    "space" s on b.space_id = s.space_id
                where   b.booking_id = $1;
                """,
                booking_id,
            )
        else:
            assert not task_queue


@pytest.mark.asyncio
class TestPaymentOverdueEmails:
    @staticmethod
    async def _get_booking(conn, test_case):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    "role" r on aor.role_id = r.role_id
            join    "space" s on b.space_id = s.space_id
            join    venue v on s.venue_id = v.venue_id
            order by random()
            limit   1;
            """
        )
        assert booking_id

        # prepare booking for the test case
        payment_expiration_time = datetime.datetime.now() + datetime.timedelta(
            hours=23
        )
        booking_status = BookingStatusTypes.PASSED.value

        if test_case == 'payment_overdue_reminder_too_early':
            payment_expiration_time = (
                datetime.datetime.now() + datetime.timedelta(hours=25)
            )
        elif test_case == 'payment_overdue_violated':
            payment_expiration_time = (
                datetime.datetime.now() - datetime.timedelta(hours=1)
            )

        if test_case == 'booking_not_passed':
            booking_status = BookingStatusTypes.PAID.value

        await conn.execute(
            """
            with updated_booking as (
                update  booking b
                set     is_afterpay_requested = $3
                ,       booking_status = $4::bookingstatuses
                where   b.booking_id = $1
            ),
            updated_order_items as (
                update  order_item oi
                set     order_item_status = 'PAID'::orderitemstatuses
                where   oi.booking_id = $1
            )
            update  "order" o
            set     order_status = 'PASSED'::orderstatuses
            ,       order_state = 'PAYMENT_PENDING'::orderstates
            ,       ts_payment_expiration_dl = $2
            where   o.booking_id = $1;
            """,
            booking_id,
            payment_expiration_time,
            test_case != 'not_a_post_payment',
            booking_status,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'payment_overdue_reminder',
            'payment_overdue_reminder_too_early',
            'payment_overdue_violated',
            'not_a_post_payment',
            'booking_not_passed',
        ],
    )
    async def test_payment_overdue_emails(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await self._get_booking(conn, test_case)

        await truncate_table(conn, 'task_queue')

        # run the cron job
        await conn.execute(
            """
            select * from send_payment_overdue_emails();
            """
        )

        # check emails
        email_tasks = await get_tasks(conn)

        if test_case == 'payment_overdue_reminder':
            assert len(email_tasks) == 1
            assert (
                email_tasks[0]['event_name']
                == EventNames.POST_PAYMENT_OVERDUE_COMING.value
            )
        elif test_case == 'payment_overdue_violated':
            assert len(email_tasks) == 1
            assert (
                email_tasks[0]['event_name']
                == EventNames.POST_PAYMENT_OVERDUE.value
            )
        else:
            assert not email_tasks
