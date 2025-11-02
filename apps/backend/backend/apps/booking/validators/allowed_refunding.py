"""
backend.apps.booking.validators.allowed_refunding
"""

from datetime import datetime

import pytz

from backend.apps.account.models import AccountModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.booking.validators.protocols import AllowedRefundingProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStatusTypes
from backend.apps.role.role_type import RoleType
from backend.reflow import Flowable


class AllowedRefunding(Flowable):
    """
    BookingProtocol |
    OrderProtocol -> (
        AllowedRefunding
    ) -> AllowedRefundingProtocol
    """

    # Inputs
    _specific_booking: BookingProtocol
    _specific_order: OrderProtocol

    async def output(self) -> AllowedRefundingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: AccountModel = self._request.get('account')
        denial_reasons = []  # reasons for booking declining denial

        booking = self._specific_booking.booking
        order = self._specific_order.order
        user_role = account.role_type  # str

        now = datetime.now(tz=pytz.UTC)
        order_cancellation_dl = datetime.fromtimestamp(
            float(order.ts_order_cancellation_dl), tz=pytz.UTC
        )
        booking_slot_start = datetime.fromtimestamp(
            float(booking.slot_start), tz=pytz.UTC
        )
        booking_status = booking.booking_status
        booking_type = booking.booking_type

        # refunding can be possible only if the event has not started yet
        has_event_started = now > booking_slot_start
        if has_event_started:
            denial_reasons.append(
                f'Event has already started for booking {booking.booking_id}'
            )

        # and the order cancellation deadline has not passed
        is_cancellation_deadline_valid = (
            now < order_cancellation_dl
            if user_role
            not in (RoleType.OWNER.value, RoleType.VENUE_MANAGER.value)
            else True
        )
        if not is_cancellation_deadline_valid:
            denial_reasons.append('Cancellation deadline has already passed')

        is_booking_status_valid = (
            booking_status == BookingStatusTypes.PAID.value
        )
        if not is_booking_status_valid:
            denial_reasons.append(
                f"Booking with status {booking_status} can't be refunded"
            )

        is_booking_type_valid = booking_type is not BookingTypes.OFFER.value
        if not is_booking_type_valid:
            denial_reasons.append(
                f"Booking with type {booking_type} can't be refunded"
            )

        is_order_status_valid = order.order_status == OrderStatusTypes.PAID
        if not is_order_status_valid:
            denial_reasons.append(
                f"Order with status {order.order_status} can't be refunded"
            )

        is_free_booking = bool(
            booking.booking_meta
            and booking.booking_meta.coupon
            and booking.booking_meta.coupon.discount_percentage == 100
            and order.order_total == 0
        )
        if is_free_booking:
            denial_reasons.append('Booking has 100% discount coupon')

        is_refunding_allowed_for_customer = all(
            [
                user_role != RoleType.OWNER.value,
                user_role != RoleType.VENUE_MANAGER.value,
                is_cancellation_deadline_valid,
                is_booking_status_valid,
                is_booking_type_valid,
                is_order_status_valid,
                not is_free_booking,
            ]
        )

        is_refunding_allowed_for_host = all(
            [
                not has_event_started,
                is_booking_status_valid,
                is_booking_type_valid,
                is_order_status_valid,
                user_role
                in [RoleType.OWNER.value, RoleType.VENUE_MANAGER.value],
                not is_free_booking,
            ]
        )

        is_allowed = not denial_reasons and (
            is_refunding_allowed_for_customer or is_refunding_allowed_for_host
        )

        return AllowedRefundingProtocol(
            is_refunding_allowed=is_allowed,
            denial_reasons=denial_reasons,
        )
