"""
backend.tests.payment.test_signals
"""

from datetime import datetime
from datetime import timedelta

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.booking.stores.protocols import (
    BookingIdProtocol,
    OriginalBookingProtocol,
)
from backend.apps.invoice.stores.protocols import DocumentSendingProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.payment.signals.created import Created
from backend.apps.payment.signals.status_altered import StatusAltered
from backend.apps.payment.stores.protocols import (
    PaymentLinkProtocol,
    UpdatedPaymentDeadlineProtocol,
)

LINK = 'https://www.mollie.com/payscreen/select-method/7UhSN1zuXS'


@pytest.mark.asyncio
class TestStatusAltered:
    _order_record = {
        'order_id': 12,
        'order_status': OrderStatusTypes.PAID,
        'order_subtotal': 400.0,
        'service_fee': 40.0,
        'vat_total': 50.0,
        'order_total_vat_excl': 450.0,
        'order_total': 500.0,
        'order_state': OrderStateTypes.PAID,
        'ts_order_cancellation_dl': datetime.now() + timedelta(days=2),
        'payment_link': 'http://aLH8gf.ZZ',
        'order_dispute_th': 24,
    }

    def _get_specific_order_protocol(self):
        return OrderProtocol(
            order=OrderModel.model_validate(self._order_record)
        )

    @staticmethod
    async def _get_updated_order_item_status_protocol(conn):
        order_items = await conn.fetch(
            """
            with selected_order_id as (
                select  o.order_id
                from    "order" o
                join    order_item oi on o.order_id = oi.order_id
                where   oi.order_item_type = 'SERVICE'::bookingorderitemtypes
                order by random()
                limit   1
            )
            select  oi.*
            from    order_item oi
            where   oi.order_id = (select order_id from selected_order_id);
            """
        )
        assert order_items
        return OrderItemsProtocol(
            order_items=[OrderItemModel(**item) for item in order_items]
        )

    async def test_status_altered(
        self,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        _signal = StatusAltered()

        _signal.input(self._get_specific_order_protocol())
        assert not _signal.is_active()

        updated_order_item_status_protocol = (
            await self._get_updated_order_item_status_protocol(conn)
        )
        _signal.input(updated_order_item_status_protocol)
        assert not _signal.is_active()

        _signal.input(
            DocumentSendingProtocol(
                is_invoice_sent=True, recipients=[], payload={}
            )
        )
        assert not _signal.is_active()

        _signal.input(
            PaymentLinkProtocol(
                link=LINK,
                payment_id=None,
                expiration_date=datetime.now(),
                is_created=False,
                redirect_url='',
                amount=100.00,
            )
        )
        assert not _signal.is_active()

        _signal.input(OriginalBookingProtocol(booking=None))
        assert not _signal.is_active()

        _signal.input(BookingIdProtocol(booking_id=1))
        assert _signal.is_active()

        result = await _signal.output()

        assert isinstance(result, OutroProtocol)
        assert result.response.status == 200


@pytest.mark.asyncio
class TestSignals:
    async def test_signals(self):
        signal_ = Created()

        payment_link_protocol = PaymentLinkProtocol(
            link=LINK,
            payment_id=None,
            expiration_date=datetime.now(),
            is_created=True,
            redirect_url='',
            amount=100.00,
        )
        signal_.input(payment_link_protocol)
        assert not signal_.is_active()

        updated_payment_deadline_protocol = UpdatedPaymentDeadlineProtocol(
            is_updated=True
        )
        signal_.input(updated_payment_deadline_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
