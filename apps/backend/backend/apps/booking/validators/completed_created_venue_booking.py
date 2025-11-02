"""
backend.apps.booking.validators.completed_created_venue_booking
"""

from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    CompletedCreatedVenueBookingProtocol,
)
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.reflow import Flowable


class CompletedCreatedVenueBooking(Flowable):
    """
    BookingProtocol |
    OrderProtocol |
    InvoiceProtocol |
    OrderItemsProtocol |
       ( CompletedCreatedVenueBooking ) -> CompletedCreatedVenueBookingProtocol
    """

    # Inputs
    _created_booking: BookingProtocol
    _created_order: OrderProtocol
    _created_invoice: InvoiceProtocol
    _bulk_created_order_items: OrderItemsProtocol

    async def output(self) -> CompletedCreatedVenueBookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return CompletedCreatedVenueBookingProtocol(
            booking=self._created_booking.booking,
            order=self._created_order.order,
            order_items=self._bulk_created_order_items.order_items,
        )
