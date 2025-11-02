"""
backend.tests.payout.test_triggers
"""

import pytest

from backend.apps.order.types import OrderStateTypes
from backend.tests.conftest import truncate_table


@pytest.mark.asyncio
class TestVendorPayoutInserted:
    async def test_vendor_payout_inserted(
        self,
        db_protocol_rollback,  # conftest
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'vendor_payout')

        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    organisation_bank ob on org.organisation_id = ob.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   o.order_state = 'PAID'::orderstates
            and     aor.role_id = 1 -- OWNER
            order by random()
            limit   1;
            """
        )
        assert order
        order_id = order['order_id']

        # insert new vendor_payout record to run the trigger
        await conn.execute(
            """
            insert into vendor_payout(
                payment_id, payout_status, total_paid, total_payout, service_fee, iban_number, iban_name,
                organisation_id, finance_email, recipient_name, invoice_id, order_id
            )
            select  'some_id'
            ,       'PENDING'::payoutstatus
            ,       o.total_paid
            ,       o.payout_total
            ,       org.service_fee
            ,       ob.iban
            ,       ob.bank_ascription
            ,       org.organisation_id
            ,       org.finance_email
            ,       concat(a.first_name, ' ', a.last_name)
            ,       i.invoice_id
            ,       o.order_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    organisation_bank ob on org.organisation_id = ob.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            join    invoice i on o.order_id = i.order_id
            where   o.order_id = $1
            and     aor.role_id = 1; -- OWNER
            """,
            order_id,
        )

        # check that vendor_payout record was inserted and hash added
        vendor_payout = await conn.fetchrow(
            """
            select  *
            from    vendor_payout
            where   order_id = $1
            """,
            order_id,
        )
        assert vendor_payout['payload_hash']


@pytest.mark.asyncio
class TestVendorPayoutCompleted:
    async def test_vendor_payout_completed(
        self,
        db_protocol_rollback,  # conftest
    ):
        conn = db_protocol_rollback.connection
        await truncate_table(conn, 'task_queue')

        pending_vendor_payout = await conn.fetchrow(
            """
            select  vp.*
            from    vendor_payout vp
            where   vp.payout_status = 'PENDING'::payoutstatus
            order by random()
            limit   1;
            """
        )
        assert pending_vendor_payout

        # update payout status to run the trigger
        await conn.execute(
            """
            update  vendor_payout vp
            set     payout_status = 'COMPLETED'::payoutstatus
            where   vp.payout_id = $1
            """,
            pending_vendor_payout['payout_id'],
        )

        # check that related order state was updated
        order = await conn.fetchrow(
            """
            select  *
            from    "order" o
            where   order_id = $1
            """,
            pending_vendor_payout['order_id'],
        )
        assert order['order_state'] == OrderStateTypes.PAYOUT_COMPLETED.value

        # check that task_queue record was inserted
        task_queues = await conn.fetch(
            """
            select  *
            from    task_queue;
            """,
        )
        assert len(task_queues) == 1
        assert task_queues[0]['event_name'] == 'payout_credit_note'
        assert (
            task_queues[0]['payload']['email']
            == pending_vendor_payout['finance_email']
        )
        assert (
            task_queues[0]['payload']['invoice_id']
            == pending_vendor_payout['invoice_id']
        )
        assert float(task_queues[0]['payload']['payout_amount']) == float(
            pending_vendor_payout['total_payout']
        )
