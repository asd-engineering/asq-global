"""
backend.apps.payment.signals.status_altered
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.invoice.stores.protocols import DocumentSendingProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.apps.booking.stores.protocols import (
    BookingIdProtocol,
    OriginalBookingProtocol,
)
from backend.apps.payment.stores.protocols import PaymentLinkProtocol
from backend.reflow import Flowable


class StatusAltered(Flowable):
    """
    DocumentSendingProtocol |
    OrderProtocol |
    OrderItemsProtocol |
    BookingIdProtocol |
    PaymentLinkProtocol |
    OriginalBookingProtocol -> ( StatusAltered ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _booking_id: BookingIdProtocol
    _original_booking: OriginalBookingProtocol
    _recreated_payment: PaymentLinkProtocol
    _sent_document: DocumentSendingProtocol
    _specific_order: OrderProtocol
    _updated_order_item_status: OrderItemsProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        # Retry schema:
        # https://docs.mollie.com/guides/webhooks#retry-schema
        # Just 200 OK without body
        response = web.json_response(status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
