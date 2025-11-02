"""
backend.apps.booking.validators.allowed_cancellation
"""

from datetime import datetime

import pytz

from backend.apps.account.models import AccountModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.booking.validators.protocols import (
    AllowedCancellationProtocol,
)
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.role.role_type import RoleType
from backend.reflow import Flowable


class AllowedCancellation(Flowable):
    """
    BookingProtocol |
    OrderProtocol -> (
        AllowedCancellation
    ) -> AllowedCancellationProtocol
    """

    # Inputs
    _specific_booking: BookingProtocol
    _specific_order: OrderProtocol

    async def output(self) -> AllowedCancellationProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')
        denial_reasons = []  # reasons for booking declining denial

        user_role = account.role_type
        booking = self._specific_booking.booking
        order = self._specific_order.order

        order_status = order.order_status
        order_state = order.order_state
        booking_status = booking.booking_status
        booking_type = booking.booking_type
        booking_slot_start = datetime.fromtimestamp(
            float(booking.slot_start), tz=pytz.UTC
        )
        now = datetime.now(tz=pytz.UTC)

        # cancellation can be possible only if the event has not started yet
        has_event_started = (
            now > booking_slot_start
            if user_role
            in [RoleType.OWNER.value, RoleType.VENUE_MANAGER.value]
            else False
        )

        if has_event_started:
            denial_reasons.append(
                f"Event for booking {booking.booking_id} has already started"
            )

        is_order_status_valid = order_status in (
            OrderStatusTypes.PAID.value,
            OrderStatusTypes.PENDING.value,
        )
        if not is_order_status_valid:
            denial_reasons.append(
                f"Order with status {order_status} can't be cancelled"
            )

        is_order_state_valid = order_state not in (
            OrderStateTypes.CLOSED_BY_CUSTOMER.value,
            OrderStateTypes.CLOSED_BY_HOST.value,
        )
        if not is_order_state_valid:
            denial_reasons.append(
                f"Order with state {order_state} can't be cancelled"
            )

        is_booking_status_valid = booking_status in (
            BookingStatusTypes.PAID.value,
            BookingStatusTypes.PENDING.value,
        )
        if not is_booking_status_valid:
            denial_reasons.append(
                f"Booking with status {booking_status} can't be cancelled"
            )

        is_booking_type_valid = booking_type is not BookingTypes.OFFER.value
        if not is_booking_type_valid:
            denial_reasons.append(
                f"Booking with type {booking_type} can't be cancelled"
            )

        is_allowed = all(
            [
                is_order_status_valid,
                is_order_state_valid,
                is_booking_status_valid,
                is_booking_type_valid,
                not has_event_started,
            ]
        )

        return AllowedCancellationProtocol(
            is_cancellation_allowed=is_allowed, denial_reasons=denial_reasons
        )
