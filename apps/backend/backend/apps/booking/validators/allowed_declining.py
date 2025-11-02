"""
backend.apps.booking.validators.allowed_declining
"""

from typing import List

from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.booking.validators.protocols import (
    AllowedBookingDecliningProtocol,
)
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStateTypes
from backend.reflow import Flowable


class _AllowedBookingDeclining(Flowable):
    """
    BookingProtocol |
    OrderProtocol -> (
        _AllowedBookingDeclining
    ) -> AllowedBookingDecliningProtocol
    """

    # States
    _expected_booking_statuses: List[BookingStatusTypes]
    _expected_booking_types: List[BookingTypes]
    _expected_order_states: List[OrderStateTypes]

    # Inputs
    _specific_booking: BookingProtocol
    _specific_order: OrderProtocol

    async def output(self) -> AllowedBookingDecliningProtocol:
        """
        Producing strongly typed output for other step-components
        """

        denial_reasons = []  # reasons for booking declining denial

        booking = self._specific_booking.booking
        order = self._specific_order.order
        order_state = order.order_state
        booking_status = booking.booking_status
        booking_type = booking.booking_type

        is_booking_type_valid = booking_type in self._expected_booking_types
        if not is_booking_type_valid:
            denial_reasons.append(
                f"Booking with type {booking_type} can't be declined"
            )

        is_booking_status_valid = (
            booking_status in self._expected_booking_statuses
        )
        if not is_booking_status_valid:
            denial_reasons.append(
                f"Booking with status {booking_status} can't be declined"
            )

        is_order_state_valid = order_state in self._expected_order_states
        if not is_order_state_valid:
            denial_reasons.append(
                f"Order with state {order_state} can't be declined"
            )

        is_allowed = all(
            [
                is_booking_type_valid,
                is_booking_status_valid,
                is_order_state_valid,
            ]
        )

        return AllowedBookingDecliningProtocol(
            is_declining_allowed=is_allowed, denial_reasons=denial_reasons
        )


class AllowedBookingRequestDeclining(_AllowedBookingDeclining):
    """
    BookingProtocol |
    OrderProtocol -> (
        AllowedBookingRequestDeclining
    ) -> AllowedBookingDecliningProtocol
    """

    def __init__(self, *args, **kwargs):
        """
        Validator initialization
        """

        # Booking request declining can be possible only if the booking status is `PENDING`
        self._expected_booking_statuses = [BookingStatusTypes.PENDING]
        # Booking request declining can be possible only if the booking type is request
        self._expected_booking_types = [BookingTypes.REQUEST]
        # Booking request declining can be possible only if the order state is `HOST_APPROVAL`
        self._expected_order_states = [OrderStateTypes.HOST_APPROVAL]
        super().__init__(*args, **kwargs)


class AllowedBookingOfferDeclining(_AllowedBookingDeclining):
    """
    BookingProtocol |
    OrderProtocol -> (
        AllowedBookingOfferDeclining
    ) -> AllowedBookingDecliningProtocol
    """

    def __init__(self, *args, **kwargs):
        """
        Validator initialization
        """
        # Offer declining can be possible only if the booking status is `PENDING`
        self._expected_booking_statuses = [BookingStatusTypes.PENDING]
        # Offer declining can be possible only if the booking type is `OFFER`
        self._expected_booking_types = [BookingTypes.OFFER]
        # Offer declining can be possible only if the order state is `PAYMENT_PENDING`
        self._expected_order_states = [OrderStateTypes.PAYMENT_PENDING]
        super().__init__(*args, **kwargs)
