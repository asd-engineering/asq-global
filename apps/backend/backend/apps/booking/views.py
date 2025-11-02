"""
backend.apps.booking.views
"""

from backend.apps.booking.resources.booking_creation import BookingCreation
from backend.apps.booking.resources.creating_venue_booking import (
    CreatingVenueBooking,
)
from backend.utils.views import BaseViewSet


class BookingViewSet(
    BaseViewSet,
    BookingCreation,
    CreatingVenueBooking,
):
    """
    Views for the Booking Service
    """

    prefix_api_path = ''
