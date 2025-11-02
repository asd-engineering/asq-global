"""
backend.tests.invoice.test_stores
"""

import enum
from datetime import datetime

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.booking.validators.models import RefundInputModel
from backend.apps.booking.validators.protocols import RefundPreparationProtocol
from backend.apps.event.types import EventNames
from backend.apps.invoice.extractors.protocols import (
    ExtractedInvoiceIdProtocol,
)
from backend.apps.invoice.models import InvoiceModel
from backend.apps.invoice.stores.all_invoices import (
    AllInvoicesByBookingId,
    FinanceHistory,
)
from backend.apps.invoice.stores.created_invoice import CreatedInvoice
from backend.apps.invoice.stores.protocols import (
    InvoiceProtocol,
    DocumentSendingProtocol,
    InvoicesProtocol,
    FinanceHistoryProtocol,
)
from backend.apps.invoice.stores.resent_document import ResentDocument
from backend.apps.invoice.stores.sent_document import SentDocument
from backend.apps.invoice.stores.specific_invoice import (
    SpecificInvoiceByPaymentInfo,
    SpecificInvoiceByBookingId,
)
from backend.apps.invoice.types import InvoiceTypes, PayoutStatus
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.order_item.types import OrderItemTypes, OrderItemStatuses
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.system_service.types import SystemServiceTypes
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import NotFoundError


class CreatedInvoiceTestCase(enum.Enum):
    VALID_SPACE_BOOKING = enum.auto()
    REFUND_IS_ALLOWED = enum.auto()
    REFUND_IS_NOT_ALLOWED = enum.auto()
    INVALID_ORDER = enum.auto()


@pytest.mark.asyncio
class TestCreatedInvoice:
    @staticmethod
    async def _get_order_protocol(conn, test_case):
        protocol = None

        if test_case in (
            CreatedInvoiceTestCase.VALID_SPACE_BOOKING,
            CreatedInvoiceTestCase.INVALID_ORDER,
        ):
            order_record = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                where   b.space_id is not null
                and     o.order_status = 'PENDING'::orderstatuses
                and     o.order_state is not null
                order by random()
                limit   1;
                """
            )
            assert order_record

            if test_case == CreatedInvoiceTestCase.INVALID_ORDER:
                order_record = dict(order_record)
                order_record['order_id'] = 999999
            protocol = OrderProtocol(order=OrderModel(**order_record))
        elif test_case == CreatedInvoiceTestCase.REFUND_IS_ALLOWED:
            order_record = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                where   b.space_id is not null
                and     o.order_status = 'PENDING'::orderstatuses
                order   by random()
                limit   1;
                """
            )
            assert order_record
            refund_body = {
                'amount': {
                    'currency': 'EUR',
                    'value': str(order_record.get('total_paid')),
                },
                'metadata': {'order_id': order_record.get('order_id')},
            }

            protocol = RefundPreparationProtocol(
                is_refunding_allowed=True,
                payment_id='ty_67dhgtTYi',
                refund_body=RefundInputModel(**refund_body),
            )
        elif test_case == CreatedInvoiceTestCase.REFUND_IS_NOT_ALLOWED:
            protocol = RefundPreparationProtocol(
                is_refunding_allowed=False, payment_id=None, refund_body=None
            )
        assert protocol
        return protocol

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            # Valid space order
            (
                CreatedInvoiceTestCase.VALID_SPACE_BOOKING,
                not_raises(NotFoundError),
            ),
            # Valid refund is assigned
            (
                CreatedInvoiceTestCase.REFUND_IS_ALLOWED,
                not_raises(NotFoundError),
            ),
            # Refund is not allowed - no invoice is created
            (
                CreatedInvoiceTestCase.REFUND_IS_NOT_ALLOWED,
                not_raises(NotFoundError),
            ),
            # Invalid order
            (
                CreatedInvoiceTestCase.INVALID_ORDER,
                pytest.raises(NotFoundError),
            ),
        ],
    )
    async def test_created_invoice(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = CreatedInvoice()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        order_protocol = await self._get_order_protocol(conn, test_case)
        store.input(order_protocol)
        assert store.is_active()

        # check the latest invoice from the database
        latest_invoice = await conn.fetchrow(
            """
            select * from invoice order by invoice_year, invoice_month, invoice_number desc limit 1;
            """
        )
        assert latest_invoice

        with expected_error:
            result = await store.output()
            assert isinstance(result, InvoiceProtocol)

            if test_case == CreatedInvoiceTestCase.REFUND_IS_NOT_ALLOWED:
                assert not result.invoice
            else:
                assert result.invoice
                assert result.invoice.invoice_id

                if test_case == CreatedInvoiceTestCase.REFUND_IS_ALLOWED:
                    assert result.invoice.invoice_type == InvoiceTypes.REFUND
                    assert (
                        result.invoice.order_id
                        == order_protocol.refund_body.metadata['order_id']
                    )
                else:
                    assert (
                        result.invoice.invoice_type
                        == InvoiceTypes.PROOF_OF_PAYMENT
                    )

                    assert (
                        result.invoice.order_id
                        == order_protocol.order.order_id
                    )

                # check the numeration of the invoice is correct
                prev_invoice_id = latest_invoice.get('invoice_id')
                prev_number = int(prev_invoice_id.split('/')[1])
                assert result.invoice.invoice_number - 1 == prev_number
                assert result.invoice.invoice_year == datetime.now().year
                assert result.invoice.invoice_month == datetime.now().month


@pytest.mark.asyncio
class TestSpecificInvoiceByPaymentInfo:
    @staticmethod
    async def _get_payment_info_protocol(conn, test_case):
        order_record = None
        payment_status = None
        order_id = None
        total_paid = None
        is_refund = None

        if test_case == 'invoice_after_payment':
            order_record = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                join    invoice i on o.order_id = i.order_id
                where   o.order_status = 'PAID'::orderstatuses
                order by random()
                limit   1;
                """
            )
            payment_status = 'paid'
            order_id = order_record.get('order_id')
            total_paid = order_record.get('total_paid')
            is_refund = False
        elif test_case == 'invoice_after_refund':
            order_record = await conn.fetchrow(
                """
                with _selected_order as (
                    select  o.*
                    from    "order" o
                    order by random()
                    limit   1
                ),
                _updated_invoice as (
                    update  invoice i
                    set     invoice_type = 'REFUND'::invoicetypes
                    from    _selected_order o
                    where   i.order_id = o.order_id
                    and     i.invoice_type = 'PROOF_OF_PAYMENT'::invoicetypes
                )
                select  o.*
                from    _selected_order o;
                """
            )
            payment_status = 'paid'
            order_id = order_record.get('order_id')
            total_paid = order_record.get('total_paid')
            is_refund = True
        elif test_case == 'no_invoice_found':
            order_record = await conn.fetchrow(
                """
                select  o.*
                from    "order" o
                order by random()
                limit   1;
                """
            )
            order_id = order_record.get('order_id')

            await conn.execute(
                """
                delete from invoice where order_id = $1;
                """,
                order_record.get('order_id'),
            )
            payment_status = 'paid'
            total_paid = order_record.get('total_paid')
            is_refund = False

        assert order_record

        return PaymentInfoProtocol(
            payment_status=payment_status,
            order_id=order_id,
            booking_id=order_id,
            total_paid=total_paid,
            is_refund=is_refund,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'invoice_after_payment',
            'invoice_after_refund',
            'no_invoice_found',
        ],
    )
    async def test_specific_invoice_by_payment_info(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificInvoiceByPaymentInfo()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        payment_info_protocol = await self._get_payment_info_protocol(
            conn, test_case
        )
        store.input(payment_info_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, InvoiceProtocol)

        if test_case == 'invoice_after_refund':
            assert result.invoice

            assert result.invoice.invoice_type == InvoiceTypes.REFUND
        elif test_case == 'no_invoice_found':
            assert not result.invoice
        else:
            assert result.invoice

            assert result.invoice.invoice_type == InvoiceTypes.PROOF_OF_PAYMENT


@pytest.mark.asyncio
class TestSpecificInvoiceByBookingId:
    @staticmethod
    async def _get_extracted_booking_id_protocol(conn, test_case):
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on o.booking_id = b.booking_id
            join    invoice i on i.order_id = o.order_id
            order by random()
            limit   1;
            """
        )
        assert booking_id

        if test_case == 'booking_with_no_invoice':
            await conn.execute(
                """
                delete from invoice where order_id = $1;
                """,
                booking_id,
            )

        return ExtractedBookingIdProtocol(
            booking_id=999999
            if test_case == 'invalid_booking_id'
            else booking_id
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_booking_id',
            'invalid_booking_id',
            'booking_with_no_invoice',
        ],
    )
    async def test_specific_invoice_by_booking_id(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificInvoiceByBookingId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_booking_id_protocol = (
            await self._get_extracted_booking_id_protocol(conn, test_case)
        )
        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, InvoiceProtocol)

        if test_case == 'valid_booking_id':
            assert result.invoice
            assert result.invoice.invoice_type == InvoiceTypes.PROOF_OF_PAYMENT
        else:
            assert not result.invoice


@pytest.mark.asyncio
class TestSentDocument:
    @staticmethod
    async def _get_booking_protocol(conn, booking_id, test_case):
        booking = await conn.fetchrow(
            """
            select * from booking where booking_id = $1;
            """,
            booking_id,
        )
        assert booking
        booking_model = BookingModel(**booking)

        if test_case in (
            'change_request_approval_proof_of_payment',
            'change_request_approval_proof_of_payment_needs_extra_payment',
        ):
            origin_id = await conn.fetchval(
                """
                update  booking b
                set     origin_id = (
                            select  b2.booking_id
                            from    booking b2
                            where   b2.booking_id != b.booking_id
                            order by random()
                            limit   1
                        )
                where   b.booking_id = $1
                returning b.origin_id;
                """,
                booking_id,
            )
            assert origin_id
            booking_model.origin_id = origin_id

        if test_case in (
            'order_is_not_paid',
            'change_request_approval_proof_of_payment_needs_extra_payment',
        ):
            booking_model.booking_status = BookingStatusTypes.PENDING.value

        if test_case == 'change_request_approval_proof_of_payment':
            booking_model.booking_status = BookingStatusTypes.PAID.value

        return BookingProtocol(booking=booking_model)

    @staticmethod
    async def _get_order_protocol(conn, test_case):
        order_status = OrderStatusTypes.PAID.value
        order_state = OrderStateTypes.PAID.value

        if test_case == 'change_request_approval_proof_of_payment':
            order_status = OrderStatusTypes.PENDING.value
            order_state = OrderStateTypes.HOST_APPROVAL.value

        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            join    rel_booking_account rba on b.booking_id = rba.booking_id
                    and rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account a on rba.account_id = a.account_id
            join    "space" s on b.space_id = s.space_id
            join    invoice i on o.order_id = i.order_id
            join    order_item oi on o.order_id = oi.order_id
            where   o.order_status = $1::orderstatuses
            and     o.order_state = $2::orderstates
            and     oi.order_item_type = 'SERVICE'::bookingorderitemtypes
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """,
            order_status,
            order_state,
        )
        assert order

        if test_case == 'no_proof_of_payment_for_vendor':
            # set post payment
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                order['booking_id'],
            )
            await conn.execute(
                """
                update  "order" o
                set     total_paid = o.service_fee_total
                where   o.order_id = $1;
                """,
                order['order_id'],
            )

        booking = await conn.fetchrow(
            """
            select  b.*
            ,       'something' as venue_name
            ,       'Nice space #1' as space_name
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   o.order_id = $1;
            """,
            order['order_id'],
        )
        assert booking
        order = dict(order)

        if test_case == 'order_is_not_paid':
            order['order_state'] = OrderStateTypes.PAYMENT_PENDING.value
        elif test_case == 'order_is_refunded':
            order['order_status'] = OrderStatusTypes.REFUNDED.value

        order['booking'] = dict(booking)
        return OrderProtocol(order=OrderModel(**order))

    @staticmethod
    async def _get_invoice_protocol(conn, order_id, test_case):
        if test_case == 'order_is_refunded':
            # insert REFUND invoice
            invoice_record = await conn.fetchrow(
                """
                insert into invoice(invoice_type, order_id)
                select  'REFUND'::invoicetypes
                ,       $1
                returning *;
                """,
                order_id,
            )
            assert invoice_record
        elif test_case == 'no_invoice_record_created':
            invoice_record = None
        else:
            invoice_record = await conn.fetchrow(
                """
                select  i.*
                from    invoice i
                where   i.order_id = $1;
                """,
                order_id,
            )
            assert invoice_record
        return InvoiceProtocol(
            invoice=InvoiceModel(**invoice_record) if invoice_record else None
        )

    @staticmethod
    async def _get_order_items_protocol(conn, order_id, test_case):
        order_items = await conn.fetch(
            """
            select  oi.*
            ,       s.internal_name as space_name
            ,       c.configuration_type as configuration_name
            ,       ss.system_service_name as service_name
            from    order_item oi
            left join "space" s on s.space_id = oi.reference_id
            and oi.order_item_type = 'SPACE'::bookingorderitemtypes
            left join configuration c on c.configuration_id = oi.reference_id
            and oi.order_item_type = 'CONFIGURATION'::bookingorderitemtypes
            left join system_service ss on ss.system_service_id = oi.reference_id
            and oi.order_item_type = 'SERVICE'::bookingorderitemtypes
            where   oi.order_id = $1;
            """,
            order_id,
        )
        assert order_items

        if test_case == 'email_payload_too_long':
            additional_order_item = {
                'order_item_id': 555,
                'order_id': order_id,
                'booking_id': order_id,
                'reference_id': 555,
                'order_item_type': OrderItemTypes.SERVICE,
                'service_name': 'lunch',
                'service_type': SystemServiceTypes.CATERING,
                'order_item_price': 100.0,
                'service_fee_rate': 10,
                'service_fee': 10.0,
                'vat_rate': 21,
                'vat': 21.0,
                'order_item_total': 131.0,
                'discount': 0,
                'order_item_status': OrderItemStatuses.PAID,
            }
            # Creating a list of 20 copies of the original dictionary
            list_of_dicts = [additional_order_item.copy() for _ in range(20)]
            order_items.extend(list_of_dicts)
        return OrderItemsProtocol(
            order_items=[
                OrderItemModel(**order_item) for order_item in order_items
            ]
        )

    @pytest.mark.parametrize(
        'test_case,expected_sending,expected_recipients_number',
        [
            # Order is paid successfully
            ('normal_order_is_paid', True, 1),
            # Order is refunded successfully
            ('order_is_refunded', True, 1),
            # Order status was changed to something else then `PAID`
            ('order_is_not_paid', False, 0),
            # Order is paid successfully by a payer (multiple recipients)
            ('order_is_paid_by_payer', True, 2),
            # New proof of payment after change request approval
            (
                'change_request_approval_proof_of_payment',
                True,
                1,
            ),
            # Proof of payment is not sent after change request approval with higher total
            (
                'change_request_approval_proof_of_payment_needs_extra_payment',
                False,
                0,
            ),
            # Vendor does not receive proof of payment when post-payment is made
            ('no_proof_of_payment_for_vendor', False, 0),
            # No invoice found
            ('no_invoice_record_created', False, 0),
            # Invoice payload is too long
            ('email_payload_too_long', True, 1),
        ],
    )
    async def test_sent_invoice(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_sending,
        expected_recipients_number,
    ):
        conn = db_protocol_rollback.connection

        # clean `task_queue` table
        await truncate_table(conn, 'task_queue')

        # clean payers
        await conn.execute(
            """
            delete from rel_booking_account where relation_type = 'payer'::bookingaccountrelationtypes;
            """
        )

        store = SentDocument()

        specific_order_protocol = await self._get_order_protocol(
            conn, test_case
        )
        store.input(specific_order_protocol)
        assert not store.is_active()
        booking_id = specific_order_protocol.order.booking_id

        specific_booking_protocol = await self._get_booking_protocol(
            conn, booking_id, test_case
        )
        store.input(specific_booking_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        order_id = specific_order_protocol.order.order_id
        updated_order_item_status_protocol = (
            await self._get_order_items_protocol(conn, order_id, test_case)
        )
        store.input(updated_order_item_status_protocol)
        assert not store.is_active()

        order_id = specific_order_protocol.order.order_id
        specific_invoice_protocol = await self._get_invoice_protocol(
            conn, order_id, test_case
        )
        store.input(specific_invoice_protocol)
        assert store.is_active()

        if test_case == 'order_is_paid_by_payer':
            # insert the booking payer
            payer = await conn.fetchrow(
                """
                insert into rel_booking_account(account_id, booking_id, relation_type)
                select  a.account_id
                ,       o.booking_id
                ,       'payer'::bookingaccountrelationtypes
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                join    rel_booking_account rba on true
                join    account a on true
                where   a.account_id != rba.account_id
                and     o.order_id = $1
                order by random()
                limit   1
                returning *;
                """,
                order_id,
            )
            assert payer
        else:
            # ensure the recipient is single booker
            await conn.execute(
                """
                delete from rel_booking_account where booking_id = (
                    select booking_id from "order" where order_id = $1
                ) and relation_type = 'payer'::bookingaccountrelationtypes;
                """,
                order_id,
            )

        result = await store.output()
        assert isinstance(result, DocumentSendingProtocol)
        assert result.is_invoice_sent == expected_sending
        assert len(result.recipients) == expected_recipients_number

        # check the `task_queue` record is successfully inserted
        task_queue = await conn.fetchrow(
            """
            select * from task_queue order by ts_created desc limit 1;
            """
        )

        if test_case in (
            'normal_order_is_paid',
            'order_is_refunded',
            'order_is_paid_by_payer',
            'change_request_approval_proof_of_payment',
            'email_payload_too_long',
        ):
            assert task_queue
            assert (
                task_queue['event_name'] == EventNames.PROOF_OF_PAYMENT.value
                if test_case != 'order_is_refunded'
                else EventNames.INVOICE_ON_REFUND.value
            )
            assert result.payload == task_queue['payload']

            recipients = result.payload.get('email') or result.payload.get(
                'emails'
            )
            assert len(recipients) == expected_recipients_number
        else:
            assert not task_queue
            assert not result.payload
            assert not result.is_invoice_sent


@pytest.mark.asyncio
class TestAllInvoicesByBookingIdForVendor:
    @staticmethod
    async def _get_booking_id(conn, test_case):
        paid_booking = await conn.fetchrow(
            """
            select  b.booking_id, o.order_id, org.organisation_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account vendor on aor.account_id = vendor.account_id
            join    rel_booking_account rba on rba.booking_id = b.booking_id
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account booker on rba.account_id = booker.account_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     o.order_status = 'PAID'::orderstatuses
            and     b.is_afterpay_requested is false
            and     vendor.account_state = 'VENDOR'::accountstates
            order by random()
            limit   1;
            """
        )
        assert paid_booking
        booking_id = paid_booking['booking_id']

        if test_case in (
            'has_payouts',
            'has_post_payment_invoice_and_payout',
            'should_not_see_documents_of_other_vendors',
        ):
            order_id = paid_booking['order_id']
            if test_case == 'should_not_see_documents_of_other_vendors':
                new_order_id = await conn.fetchval(
                    """
                    select order_id from "order" where order_id <> $1 order by random() limit 1;
                    """,
                    order_id,
                )
                order_id = new_order_id

            await conn.execute(
                """
                insert into invoice(invoice_type, order_id)
                select  'PAYOUT'::invoicetypes, $1;
                """,
                order_id,
            )

        if test_case in (
            'has_post_payment_invoice',
            'has_post_payment_invoice_and_payout',
            'should_not_see_documents_for_guests',
        ):
            order_id = paid_booking['order_id']
            await conn.execute(
                """
                insert into invoice(invoice_type, order_id)
                select  'INVOICE'::invoicetypes, $1;
                """,
                order_id,
            )

            if test_case == 'should_not_see_documents_for_guests':
                await conn.execute(
                    """
                    insert into invoice(invoice_type, order_id)
                    select  'REFUND'::invoicetypes, $1;
                    """,
                    order_id,
                )

            if test_case == 'has_only_proof_of_payment':
                await conn.execute(
                    """
                    insert into invoice(invoice_type, order_id)
                    select  'PROOF_OF_PAYMENT'::invoicetypes, $1;
                    """,
                    order_id,
                )

            if test_case != 'should_not_see_documents_for_guests':
                await conn.execute(
                    """
                    update booking set is_afterpay_requested = true where booking_id = $1;
                    """,
                    booking_id,
                )

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    async def _get_vendor_account(conn, booking_id):
        account = await conn.fetchrow(
            """
            select  a.*, o.organisation_id
            from    account a
            join    account_organisation_role aor on a.account_id = aor.account_id
            join    organisation o on aor.organisation_id = o.organisation_id
            join    booking b on o.organisation_id = b.organisation_id
            join    "role" r on aor.role_id = r.role_id
            where   r.role_type = 'OWNER'::roletype
            and     b.booking_id = $1;
            """,
            booking_id,
        )
        assert account

        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_payouts',
            'has_no_financial_documents',
            'has_post_payment_invoice',
            'has_only_proof_of_payment',
            'has_post_payment_invoice_and_payout',
            'should_not_see_documents_for_guests',
            'should_not_see_documents_of_other_vendors',
        ],
    )
    async def test_all_invoices_by_booking_id_for_vendor(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        await truncate_table(conn, 'invoice')

        extracted_booking_id_protocol = await self._get_booking_id(
            conn, test_case
        )
        booking_id = extracted_booking_id_protocol.booking_id

        req['account'] = await self._get_vendor_account(conn, booking_id)

        store = AllInvoicesByBookingId(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, InvoicesProtocol)

        if test_case == 'has_payouts':
            assert len(result.invoices) == 1
            assert result.invoices[0].invoice_type == InvoiceTypes.PAYOUT
        elif test_case == 'has_post_payment_invoice':
            assert len(result.invoices) == 1
            assert result.invoices[0].invoice_type == InvoiceTypes.INVOICE
        elif test_case == 'has_post_payment_invoice_and_payout':
            assert len(result.invoices) == 2
            for document in result.invoices:
                assert document.invoice_type in [
                    InvoiceTypes.INVOICE,
                    InvoiceTypes.PAYOUT,
                ]
        else:
            assert not result.invoices


@pytest.mark.asyncio
class TestAllInvoicesByBookingIdForGuest:
    @staticmethod
    async def _get_booking_id(conn, test_case):
        paid_booking = await conn.fetchrow(
            """
            select  b.booking_id, o.order_id, org.organisation_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            join    order_item oi on b.booking_id = oi.booking_id
            join    organisation org on b.organisation_id = org.organisation_id
            join    account_organisation_role aor on org.organisation_id = aor.organisation_id
            join    "role" r on aor.role_id = r.role_id
            join    account vendor on aor.account_id = vendor.account_id
            join    rel_booking_account rba on rba.booking_id = b.booking_id
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    account booker on rba.account_id = booker.account_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     o.order_status = 'PAID'::orderstatuses
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """
        )
        assert paid_booking
        booking_id = paid_booking['booking_id']

        if test_case in (
            'booker_with_invoice_and_refund',
            'has_no_access_to_documents_of_another_booking',
            'payer_with_invoice_and_refund',
        ):
            order_id = paid_booking['order_id']
            if test_case == 'has_no_access_to_documents_of_another_booking':
                new_order_id = await conn.fetchval(
                    """
                    select order_id from "order" where order_id <> $1 order by random() limit 1;
                    """,
                    order_id,
                )
                order_id = new_order_id

            # insert invoice and refund
            await conn.execute(
                """
                insert into invoice(invoice_type, order_id)
                select  'INVOICE'::invoicetypes, $1;
                """,
                order_id,
            )
            await conn.execute(
                """
                insert into invoice(invoice_type, order_id)
                select  'REFUND'::invoicetypes, $1;
                """,
                order_id,
            )
        elif test_case == 'has_no_access_to_documents_if_post_payment':
            order_id = paid_booking['order_id']
            await conn.execute(
                """
                insert into invoice(invoice_type, order_id)
                select  'INVOICE'::invoicetypes, $1;
                """,
                order_id,
            )
            await conn.execute(
                """
                update booking set is_afterpay_requested = true where booking_id = $1;
                """,
                booking_id,
            )
        elif test_case == 'has_proof_of_payment':
            order_id = paid_booking["order_id"]
            await conn.execute(
                """
                insert into invoice(invoice_type, order_id)
                select  'PROOF_OF_PAYMENT'::invoicetypes, $1;
                """,
                order_id,
            )

        return ExtractedBookingIdProtocol(booking_id=booking_id)

    @staticmethod
    async def _get_guest_account(conn, booking_id, test_case):
        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            join    rel_booking_account rba on a.account_id = rba.account_id
            and     rba.relation_type = 'booker'::bookingaccountrelationtypes
            join    booking b on rba.booking_id = b.booking_id
            where   b.booking_id = $1;
            """,
            booking_id,
        )
        assert account

        await conn.execute(
            """
            update account set account_state = 'BOOKER'::accountstates where account_id = $1;
            """,
            account['account_id'],
        )

        if test_case == 'payer_with_invoice_and_refund':
            await conn.execute(
                """
                update  rel_booking_account rba
                set     relation_type = 'payer'::bookingaccountrelationtypes
                where   rba.account_id = $1 and rba.booking_id = $2;
                """,
                account['account_id'],
                booking_id,
            )

        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case',
        [
            'booker_with_invoice_and_refund',
            'has_no_documents',
            'has_proof_of_payment',
            'has_no_access_to_documents_of_another_booking',
            'has_no_access_to_documents_if_post_payment',
            'payer_with_invoice_and_refund',
        ],
    )
    async def test_all_invoices_by_booking_id(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        await truncate_table(conn, 'invoice')

        extracted_booking_id_protocol = await self._get_booking_id(
            conn, test_case
        )
        booking_id = extracted_booking_id_protocol.booking_id

        req['account'] = await self._get_guest_account(
            conn, booking_id, test_case
        )

        store = AllInvoicesByBookingId(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        store.input(extracted_booking_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, InvoicesProtocol)

        if test_case in (
            'booker_with_invoice_and_refund',
            'payer_with_invoice_and_refund',
        ):
            assert len(result.invoices) == 2
            for document in result.invoices:
                assert document.invoice_type in [
                    InvoiceTypes.INVOICE,
                    InvoiceTypes.REFUND,
                ]
        elif test_case == 'has_proof_of_payment':
            assert len(result.invoices) == 1
            assert (
                result.invoices[0].invoice_type
                == InvoiceTypes.PROOF_OF_PAYMENT
            )
        else:
            assert not result.invoices


@pytest.mark.asyncio
class TestFinanceHistory:
    @staticmethod
    async def _get_vendor_account(conn, test_case):
        account = await conn.fetchrow(
            """
            select      a.*, null as role_type, o.organisation_id, o2.order_id
            from        account a
            join        account_organisation_role aor on a.account_id = aor.account_id
            join        organisation o on aor.organisation_id = o.organisation_id
            join        venue v on o.organisation_id = v.organisation_id
            join        booking b on b.organisation_id = o.organisation_id
            join        "order" o2 on b.booking_id = o2.booking_id
            join        vendor_payout vp on vp.order_id = o2.order_id
            left join   rel_booking_account rba on a.account_id = rba.account_id
            where       rba.account_id is null
            order by    random()
            limit       1;
            """
        )
        assert account
        account_as_dict = dict(account)

        await conn.execute(
            """
            insert into invoice(invoice_type, order_id)
            select  'PAYOUT'::invoicetypes
            ,       $1
            returning *;
            """,
            account['order_id'],
        )

        if test_case == 'vendor_in_a_guest_mode':
            account_as_dict['account_state'] = UserRoleStates.BOOKER

        if test_case == 'vendor_has_post_payments':
            # get random paid booking ID
            booking_id = await conn.fetchval(
                """
                select  b.booking_id
                from    booking b
                join    "order" o on b.booking_id = o.booking_id
                where   b.booking_status = 'PAID'::bookingstatuses
                and     o.order_status = 'PAID'::orderstatuses
                and     b.is_afterpay_requested is false
                order by random()
                limit   1;
                """
            )
            assert booking_id

            # set booking as post payment
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                ,       organisation_id = $2
                where   b.booking_id = $1;
                """,
                booking_id,
                account_as_dict['organisation_id'],
            )

            # create the invoice for the paid booking
            invoice = await conn.fetchrow(
                """
                insert into invoice(invoice_type, order_id)
                select  'INVOICE'::invoicetypes
                ,       o.order_id
                from    "order" o
                join    booking b on o.booking_id = b.booking_id
                where   b.booking_id = $1
                returning *;
                """,
                booking_id,
            )
            assert invoice
        return AccountModel(**account_as_dict)

    @staticmethod
    async def _get_guest_account(conn, test_case):
        if test_case == 'booker_has_no_bookings':
            account = await conn.fetchrow(
                """
                select      a.*
                from        account a
                left join   account_organisation_role aor on a.account_id = aor.account_id
                left join   rel_booking_account rba on rba.account_id = a.account_id
                where       aor.account_id is null
                and         rba.relation_type is null
                and         a.account_state = 'BOOKER'::accountstates
                order by    random()
                limit       1;
                """
            )
            assert account
            return AccountModel(**account)

        # get random paid booking ID
        booking_id = await conn.fetchval(
            """
            select  b.booking_id
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   b.booking_status = 'PAID'::bookingstatuses
            and     o.order_status = 'PAID'::orderstatuses
            and     b.is_afterpay_requested is false
            order by random()
            limit   1;
            """
        )
        assert booking_id

        if test_case == 'booker_has_only_afterpay_bookings':
            # set booking as post payment
            await conn.execute(
                """
                update  booking b
                set     is_afterpay_requested = true
                where   b.booking_id = $1;
                """,
                booking_id,
            )

        account = await conn.fetchrow(
            """
            select  a.*
            from    account a
            where   a.account_state = 'BOOKER'::accountstates
            order by random()
            limit   1;
            """
        )
        assert account
        account_id = account['account_id']

        if test_case in (
            'booker_has_bookings',
            'booker_has_only_afterpay_bookings',
        ):
            relation_type = 'booker'
        else:
            relation_type = 'payer'

        await conn.execute(
            """
            insert into rel_booking_account(account_id, booking_id, relation_type)
            select  $1, $2, $3::bookingaccountrelationtypes;
            """,
            account_id,
            booking_id,
            relation_type,
        )

        # get any pending booking and assign it to the selected user
        # to test that only paid booking will return
        # https://asq.atlassian.net/browse/WM-2369
        pending_booking = await conn.fetchrow(
            """
            with pending_booking as (
                select      b.booking_id
                from        booking b
                join        "order" o on b.booking_id = o.booking_id
                where       b.booking_status = 'PENDING'::bookingstatuses
                and         b.is_afterpay_requested is false
                order by    random()
                limit       1
            )
            insert into rel_booking_account(account_id, booking_id, relation_type)
            values (
                $1,
                (select booking_id from pending_booking),
                $2::bookingaccountrelationtypes
            )
            returning account_id, booking_id, relation_type;
            """,
            account_id,
            'booker',
        )
        assert pending_booking

        # create the invoice for the paid booking
        invoice = await conn.fetchrow(
            """
            insert into invoice(invoice_type, order_id)
            select  'INVOICE'::invoicetypes
            ,       o.order_id
            from    "order" o
            join    booking b on o.booking_id = b.booking_id
            where   b.booking_id = $1
            returning *;
            """,
            booking_id,
        )
        assert invoice
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case,expected_history_length',
        [
            ('booker_has_bookings', 1),
            ('booker_has_no_bookings', 0),
            ('booker_has_only_afterpay_bookings', 0),
            ('payer_has_paid_bookings', 1),
        ],
    )
    async def test_all_customer_finance_history(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_history_length,
    ):
        conn = db_protocol_rollback.connection

        # remove all mock generated invoices
        await truncate_table(conn, 'invoice')
        await truncate_table(conn, 'rel_booking_account')

        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_guest_account(conn, test_case)

        store = FinanceHistory(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, FinanceHistoryProtocol)
        assert len(result.finance_history) == expected_history_length

        # check guest users are not supplied with the payouts details
        # https://asq.atlassian.net/browse/WM-2317
        # for cases when the current user is a vendor in a guest state
        for record in result.finance_history:
            assert record.invoice_type
            assert not record.payout_id
            assert record.payout_status not in (
                None,
                PayoutStatus.FAILED.value,
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'vendor_has_payouts',
            'vendor_in_a_guest_mode',
            'vendor_has_post_payments',
        ],
    )
    async def test_all_vendor_finance_history(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')

        # remove all mock generated invoices
        # await truncate_table(conn, 'invoice')
        # await truncate_table(conn, 'rel_booking_account')

        req['account'] = await self._get_vendor_account(conn, test_case)

        store = FinanceHistory(request=req)

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, FinanceHistoryProtocol)

        # check the store result is correct
        # vendor must see only payouts and post payment invoices but when the vendor is in a guest state
        # the `customer_finance_history.sql` query must be executed (no results)
        if test_case == 'vendor_has_payouts':
            assert len(result.finance_history) == 1
            assert (
                result.finance_history[0].invoice_type == InvoiceTypes.PAYOUT
            )
        elif test_case == 'vendor_has_post_payments':
            assert len(result.finance_history) == 3
            for record in result.finance_history:
                assert record.invoice_type in [
                    InvoiceTypes.PROOF_OF_PAYMENT,
                    InvoiceTypes.INVOICE,
                    InvoiceTypes.PAYOUT,
                ]
        else:
            assert not result.finance_history


@pytest.mark.asyncio
class TestSentDocumentHelperMethods:
    async def test_prepare_order(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            where   o.order_status = 'PAID'::orderstatuses
            order by random()
            limit   1;
            """
        )
        assert order
        order_as_dict = dict(order)

        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   o.order_id = $1;
            """,
            order_as_dict['order_id'],
        )
        assert booking

        order_as_dict['booking'] = dict(booking)
        order_as_dict['booking'][
            'booking_start'
        ] = f'{booking["booking_start"]:%d %b %Y, %H:%M}'
        order_as_dict['booking'][
            'booking_end'
        ] = f'{booking["booking_end"]:%d %b %Y, %H:%M}'

        booking_start = booking['booking_start']
        booking_end = booking['booking_end']

        store = SentDocument()
        prepared_order = store._prepare_order(order_as_dict)

        assert isinstance(prepared_order, dict)
        assert prepared_order['total_paid'] == round(
            order_as_dict['total_paid'], 2
        )
        assert prepared_order['order_total'] == round(
            order_as_dict['order_total'], 2
        )
        assert prepared_order['order_total_vat_excl'] == round(
            order_as_dict['order_total_vat_excl'], 2
        )
        assert prepared_order['service_fee'] == round(
            order_as_dict['service_fee'], 2
        )
        assert prepared_order['refunded_total'] == round(
            order_as_dict['refunded_total'], 2
        )

        assert (
            prepared_order['booking']['booking_start']
            == f'{booking_start:%H:%M}'
        )
        assert (
            prepared_order['booking']['booking_end'] == f'{booking_end:%H:%M}'
        )
        assert (
            prepared_order['booking']['booking_date']
            == f'{booking_start:%d-%m-%Y}'
        )

    async def test_prepare_order_items(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        order_items = await conn.fetch(
            """
            select  oi.*
            from    "order" o
            join    order_item oi on o.order_id = oi.order_id
            where   o.order_status = 'PAID'::orderstatuses
            order by random();
            """
        )
        assert order_items
        order_items_as_list = [dict(order_item) for order_item in order_items]

        store = SentDocument()
        prepared_order_items = store._prepare_order_items(order_items_as_list)

        assert isinstance(prepared_order_items, list)

        for i in range(len(order_items)):
            assert prepared_order_items[i][
                'order_item_total_vat_excl'
            ] == round(
                order_items_as_list[i]['order_item_total']
                - order_items_as_list[i]['vat']
                - order_items_as_list[i]['service_fee'],
                2,
            )

    async def test_prepare_vat_breakdown(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        # get order with at least 2 order items
        order = await conn.fetchrow(
            """
            select  o.*
            from    "order" o
            join    order_item oi on o.order_id = oi.order_id
            where   o.order_status = 'PAID'::orderstatuses
            group by o.order_id
            having  count(oi) > 2
            order by random()
            limit   1;
            """
        )
        assert order
        order_as_dict = dict(order)
        booking = await conn.fetchrow(
            """
            select  b.*
            from    booking b
            join    "order" o on b.booking_id = o.booking_id
            where   o.order_id = $1;
            """,
            order_as_dict['order_id'],
        )
        assert booking

        order_as_dict['booking'] = dict(booking)
        order_as_dict['booking'][
            'booking_start'
        ] = f'{booking["booking_start"]:%d %b %Y, %H:%M}'
        order_as_dict['booking'][
            'booking_end'
        ] = f'{booking["booking_end"]:%d %b %Y, %H:%M}'

        order_items = await conn.fetch(
            """
            select  oi.*
            from    order_item oi
            where   oi.order_id = $1;
            """,
            order_as_dict['order_id'],
        )
        assert order_items
        order_items_as_list = [dict(order_item) for order_item in order_items]

        store = SentDocument()
        prepared_order = store._prepare_order(order_as_dict)
        prepared_order_items = store._prepare_order_items(order_items_as_list)

        vat_breakdown = store._prepare_vat_breakdown(
            prepared_order, prepared_order_items
        )

        assert isinstance(vat_breakdown, dict)

        vat_9_items_total = 0.0
        vat_9_vat_total = 0.0
        vat_21_items_total = round(float(prepared_order['service_fee']), 2)
        vat_21_vat_total = round(
            float(prepared_order['service_fee']) * 0.21, 2
        )

        for order_item in prepared_order_items:
            if order_item['vat_rate'] == 9:
                vat_9_items_total += float(
                    order_item['order_item_total_vat_excl']
                )
                vat_9_vat_total += (
                    float(order_item['order_item_total_vat_excl']) * 0.09
                )
            elif order_item['vat_rate'] == 21:
                vat_21_items_total += float(
                    order_item['order_item_total_vat_excl']
                )
                vat_21_vat_total += (
                    float(order_item['order_item_total_vat_excl']) * 0.21
                )

        assert vat_breakdown['vat_9']['items_total'] == round(
            vat_9_items_total, 2
        )
        assert vat_breakdown['vat_9']['vat_total'] == round(vat_9_vat_total, 2)
        assert vat_breakdown['vat_21']['items_total'] == round(
            vat_21_items_total, 2
        )
        assert is_nearly_equal(
            round(vat_breakdown['vat_21']['vat_total'], 2),
            round(vat_21_vat_total, 2),
        )

        # check the amount in the breakdown equals the order amount VAT excluding
        assert float(round(order_as_dict['order_total_vat_excl'], 2)) == float(
            round(
                vat_breakdown['vat_9']['items_total']
                + vat_breakdown['vat_21']['items_total'],
                2,
            )
        )

        # check the VAT sum in the breakdown equals the VAT in the order
        assert is_nearly_equal(
            round(float(order_as_dict['vat_total']), 2),
            round(
                (
                    vat_breakdown['vat_9']['vat_total']
                    + vat_breakdown['vat_21']['vat_total']
                ),
                2,
            ),
        )


def is_nearly_equal(a: float, b: float) -> bool:
    """
    Checks if two numbers are nearly equal. For example, 91.25 and 91.26 results in `True`.
    The prices rounding in the database and in the tests differs sometimes due to different flooring in PostgreSQL
    and python. To let tests pass, we do not consider a difference in rounding (+/- 0.01).
    """

    return a in [b, b + 0.01, b - 0.01]


class ResentDocumentTestCase(enum.Enum):
    HAS_INVOICE_DOCUMENT = enum.auto()
    HAS_REFUND_DOCUMENT = enum.auto()
    HAS_PAYOUT_DOCUMENT = enum.auto()
    MULTIPLE_RECIPIENTS_REPLACED_WITH_SINGLE = enum.auto()
    HAS_NO_MATCHING_TASK = enum.auto()
    HAS_NOTIFICATION_DISABLED = enum.auto()


@pytest.mark.asyncio
class TestResentDocument:
    @pytest.mark.parametrize(
        'test_case',
        [
            ResentDocumentTestCase.HAS_INVOICE_DOCUMENT,
            ResentDocumentTestCase.HAS_REFUND_DOCUMENT,
            ResentDocumentTestCase.HAS_PAYOUT_DOCUMENT,
            ResentDocumentTestCase.MULTIPLE_RECIPIENTS_REPLACED_WITH_SINGLE,
            ResentDocumentTestCase.HAS_NO_MATCHING_TASK,
            ResentDocumentTestCase.HAS_NOTIFICATION_DISABLED,
        ],
    )
    async def test_resent_document(
        self,
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = account_protocol.account

        await truncate_table(conn, 'task_queue')

        store = ResentDocument(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        # dummy invoice_id
        invoice_id = '2021-5/234'

        # insert task_queue record
        event_name = EventNames.INVOICE_ON_PAYMENT.value
        payload = {
            'email': account_protocol.account.email,
            'order': {'booking': {'payment_invoice_id': invoice_id}},
        }

        if test_case == ResentDocumentTestCase.HAS_REFUND_DOCUMENT:
            event_name = EventNames.INVOICE_ON_REFUND.value
        elif test_case == ResentDocumentTestCase.HAS_PAYOUT_DOCUMENT:
            event_name = EventNames.PAYOUT_CREDIT_NOTE.value
            payload = {
                'email': account_protocol.account.email,
                'invoice_id': invoice_id,
            }
        elif (
            test_case
            == ResentDocumentTestCase.MULTIPLE_RECIPIENTS_REPLACED_WITH_SINGLE
        ):
            payload = {
                'emails': [
                    account_protocol.account.email,
                    'another_email@asq.global',
                ],
                'order': {'booking': {'payment_invoice_id': invoice_id}},
            }
        elif test_case == ResentDocumentTestCase.HAS_NO_MATCHING_TASK:
            payload = {
                'email': account_protocol.account.email,
                'invoice_id': '2020-5/222',
            }

        if test_case != ResentDocumentTestCase.HAS_NOTIFICATION_DISABLED:
            task_message = await conn.fetchrow(
                """
                insert into task_queue(event_name, payload)
                select  $1, $2
                returning *;
                """,
                event_name,
                payload,
            )
            assert task_message
        else:
            task_message = {}

        extracted_invoice_id_protocol = ExtractedInvoiceIdProtocol(
            invoice_id=invoice_id
        )
        store.input(extracted_invoice_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, DocumentSendingProtocol)

        task_queue = await conn.fetchrow(
            """
            select * from task_queue order by task_id desc limit 1;
            """
        )

        if test_case in (
            ResentDocumentTestCase.HAS_INVOICE_DOCUMENT,
            ResentDocumentTestCase.HAS_REFUND_DOCUMENT,
            ResentDocumentTestCase.HAS_PAYOUT_DOCUMENT,
        ):
            # check the `task_queue` record is successfully copied with recipient replacement
            assert result.is_invoice_sent
            assert task_message['task_id'] != task_queue['task_id']
            assert task_message['event_name'] == task_queue['event_name']
            assert (
                task_message['payload']['email']
                == task_queue['payload']['email']
            )
            assert not task_message['payload'].get('emails')
            assert result.payload == task_queue['payload']
        elif test_case == ResentDocumentTestCase.HAS_NO_MATCHING_TASK:
            assert not result.is_invoice_sent
            assert dict(task_message) == dict(task_queue)
            assert not result.payload
        elif test_case == ResentDocumentTestCase.HAS_NOTIFICATION_DISABLED:
            assert not result.is_invoice_sent
            assert not task_queue
            assert not result.payload
        else:
            assert result.is_invoice_sent
            assert not task_message['payload'].get('email')
            assert (
                task_queue['payload']['email']
                == account_protocol.account.email
            )
            assert result.payload == task_queue['payload']
