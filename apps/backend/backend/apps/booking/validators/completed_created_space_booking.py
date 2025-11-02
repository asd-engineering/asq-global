"""
backend.apps.booking.validators.completed_created_space_booking
"""
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    CompletedCreatedSpaceBookingProtocol,
)
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.reflow import Flowable


class CompletedCreatedSpaceBooking(Flowable):
    """
    BookingProtocol |
    OrderProtocol |
    InvoiceProtocol |
    OrderItemsProtocol |
    BookingAccountProtocol |
    AnalyticsWebhookProtocol
       ( CompletedCreatedSpaceBooking ) -> CompletedCreatedSpaceBookingProtocol
    """

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _created_booking: BookingProtocol
    _created_order: OrderProtocol
    _created_invoice: InvoiceProtocol
    _bulk_created_order_items: OrderItemsProtocol
    _booking_account: BookingAccountProtocol

    async def output(self) -> CompletedCreatedSpaceBookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return CompletedCreatedSpaceBookingProtocol(
            booking=self._created_booking.booking,
            order=self._created_order.order,
            order_items=self._bulk_created_order_items.order_items,
        )
