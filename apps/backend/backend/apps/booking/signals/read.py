"""
backend.apps.booking.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingIdProtocol,
    OriginalBookingProtocol,
    BookingsProtocol,
)
from backend.apps.calendar.stores.protocols import CalendarEventsProtocol
from backend.apps.invoice.stores.protocols import DocumentSendingProtocol
from backend.apps.organisation_reliability_rating.stores.protocols import (
    OrganisationRatingProtocol,
)
from backend.reflow import Flowable


class Read(Flowable):
    """
    BookingProtocol |
    BookingsProtocol |
    CalendarEventsProtocol |
    DocumentSendingProtocol |
    BookingIdProtocol |
    OrganisationRatingProtocol |
    OriginalBookingProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _booking: BookingProtocol
    _bookings: BookingsProtocol
    _booking_id: BookingIdProtocol
    _calendar_events: CalendarEventsProtocol
    _organisation_rating: OrganisationRatingProtocol
    _original_booking: OriginalBookingProtocol
    _sent_document: DocumentSendingProtocol

    def is_active(self) -> bool:
        """
        Define the components' readiness.
        """

        return hasattr(self, '_booking')

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = (
            self._booking.booking.model_dump()
            if self._booking.booking
            else None
        )
        return GraphOutroProtocol(response=response, is_ready=True)
