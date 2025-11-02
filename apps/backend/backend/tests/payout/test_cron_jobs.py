"""
backend.tests.payout.test_cron_jobs
"""

import pytest

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.event.types import EventNames
from backend.apps.invoice.types import InvoiceTypes, PayoutStatus
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.tests.conftest import truncate_table
from backend.tests.event.test_notification_triggers import (
    get_tasks,
)


@pytest.mark.asyncio
class TestCheckForPayouts:
    @pytest.mark.parametrize(
        'test_case',
        [
            'booking_has_valid_payout',
            'booking_with_coupon_has_valid_payout',
            'guest_cancelled_booking_outside_deadline',
            'guest_cancelled_booking_within_deadline',
            'dispute_opened',
            'booking_not_passed',
            'dispute_deadline_not_finished',
            'iban_details_not_active',
            'no_iban_details',
            'no_payment_id',
            'booking_with_100_discount',
            'prospect_booking',
        ],
    )
    async def test_check_for_payouts(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'organisation_bank')

        # get booking
        booking = await conn.fetchrow(
            """
            select  b.*, o.order_id, o.total_paid, org.service_fee
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     b.ts_reservation_end > now()
            order by random()
            limit   1;
            """,
        )
        assert booking

        if test_case == 'booking_with_100_discount':
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'venue_working_time', '{}'::int[],
                            'coupon', jsonb_build_object(
                                'discount_percentage', 100
                            )
                )
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )
        elif test_case == 'booking_with_coupon_has_valid_payout':
            await conn.execute(
                """
                update  booking b
                set     booking_meta = jsonb_build_object(
                            'venue_working_time', '{}'::int[],
                            'coupon', jsonb_build_object(
                                'discount_percentage', 50
                            )
                )
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )
        elif test_case == 'prospect_booking':
            # mark booking as prospect
            await conn.execute(
                """
                update  booking b
                set     booking_meta = '{"is_prospect_booking": true}'::jsonb
                where   b.booking_id = $1;
                """,
                booking['booking_id'],
            )

        # delete all other bookings except the selected
        await conn.execute(
            """
            delete from booking where booking_id != $1;
            """,
            booking['booking_id'],
        )

        # prepare booking relation for payout
        has_dispute = test_case == 'dispute_opened'
        booking_status_map = {
            'guest_cancelled_booking_outside_deadline': BookingStatusTypes.CANCELLED.value,
            'guest_cancelled_booking_within_deadline': BookingStatusTypes.CANCELLED.value,
            'booking_not_passed': BookingStatusTypes.PAID.value,
            'prospect_booking': BookingStatusTypes.PAID.value,
            'dispute_deadline_not_finished': BookingStatusTypes.PASSED.value,
        }
        booking_status = booking_status_map.get(
            test_case, BookingStatusTypes.PASSED.value
        )
        order_status = (
            OrderStatusTypes.REFUNDED.value
            if test_case == 'guest_cancelled_booking_within_deadline'
            else OrderStatusTypes.PAID.value
        )
        is_dispute_deadline_active = test_case in (
            'dispute_deadline_not_finished',
            'guest_cancelled_booking_outside_deadline',
        )
        bank_active = test_case != 'iban_details_not_active'
        bank_iban = (
            None if test_case == 'no_iban_details' else 'NL59INGB0748545824'
        )
        payment_id = None if test_case == 'no_payment_id' else 'tyty_456565'

        await conn.execute(
            """
            with updated_order as (
                update  "order" o
                set     order_status = $5::orderstatuses
                ,       ts_order_dispute_dl = (
                            case when $6::boolean then now() + interval '2 hours'
                            else now() - interval '1 hour' end
                        )
                ,       payout_total = 100.00
                where   o.booking_id = $1
            ),
            updated_order_items as (
                update  order_item oi
                set     payment_id = $9::varchar
                ,       order_item_status = 'PAID'::orderitemstatuses
            ),
            updated_bank_details as (
                insert into organisation_bank(
                    organisation_id, bank_ascription, iban, account_type, is_joined_account,
                    country_name, is_active
                )
                values(
                    $2,
                    'collabspace SA',
                    $8,
                    'ORGANISATION',
                    true,
                    'Netherlands',
                    $7
                )
            )
            update  booking b
            set     booking_status = $4::bookingstatuses
            ,       is_on_dispute = $3
            where   b.booking_id = $1;
            """,
            booking['booking_id'],
            booking['organisation_id'],
            has_dispute,
            booking_status,
            order_status,
            is_dispute_deadline_active,
            bank_active,
            bank_iban,
            payment_id,
        )

        # run the cron job function
        await conn.execute(
            """
            select * from check_for_payouts();
            """
        )

        invoice = await conn.fetchrow(
            """
            select * from invoice where order_id = $1 and invoice_type = 'PAYOUT'::invoicetypes;
            """,
            booking['order_id'],
        )
        vendor_payout = await conn.fetchrow(
            """
            select * from vendor_payout where order_id = $1;
            """,
            booking['order_id'],
        )
        order_state = await conn.fetchval(
            """
            select order_state from "order" where booking_id = $1;
            """,
            booking['booking_id'],
        )

        if test_case in (
            'booking_has_valid_payout',
            'booking_with_coupon_has_valid_payout',
            'guest_cancelled_booking_outside_deadline',
        ):
            # check the order state has been updated
            assert order_state == OrderStateTypes.PAYOUT_PENDING.value

            # check the payout invoice was created
            assert invoice
            assert invoice['invoice_type'] == InvoiceTypes.PAYOUT.value

            # check the vendor_payout record was created
            assert vendor_payout
            assert vendor_payout['payout_status'] == PayoutStatus.PENDING.value
            assert vendor_payout['total_paid'] == booking['total_paid']
            assert vendor_payout['total_payout'] < booking['total_paid']
            assert vendor_payout['total_payout'] == 100.00
            assert vendor_payout['invoice_id'] == invoice['invoice_id']
        else:
            # check the payout was not created
            assert not invoice
            assert not vendor_payout

            # check the order state has not been updated
            assert order_state == OrderStateTypes.PAID.value

            if test_case in (
                'no_iban_details',
                'iban_details_not_active',
            ):
                # check payout details reminder task is created for host
                tasks = await get_tasks(conn)
                for task in tasks:
                    assert (
                        task['event_name']
                        == EventNames.PAYOUT_DETAILS_SUBMITTED.value
                    )
