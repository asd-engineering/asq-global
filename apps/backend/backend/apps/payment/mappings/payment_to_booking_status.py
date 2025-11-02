"""
backend.apps.payment.mappings.payment_to_booking_status
"""

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.payment.mappings.protocols import (
    PaymentToBookingStatusProtocol,
)
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


PAYMENT_TO_BOOKING_STATUSES = {
    'open': BookingStatusTypes.PENDING.value,
    'canceled': BookingStatusTypes.PENDING.value,
    'pending': BookingStatusTypes.PAYMENT_PROCESSING.value,
    'authorized': BookingStatusTypes.PENDING.value,
    'expired': BookingStatusTypes.PENDING.value,
    'failed': BookingStatusTypes.PENDING.value,
    'paid': BookingStatusTypes.PAID.value,
}


class PaymentToBookingStatus(Flowable):
    """
    PaymentInfoProtocol -> (
        PaymentToBookingStatus
    ) -> PaymentToBookingStatusProtocol
    """

    # Inputs
    _payment_info: PaymentInfoProtocol

    async def output(self) -> PaymentToBookingStatusProtocol:
        """
        Producing strongly typed output for other step-components
        """
        payment_status = self._payment_info.payment_status

        if self._payment_info.is_refund:
            booking_status = None
        else:
            booking_status = PAYMENT_TO_BOOKING_STATUSES.get(payment_status)

            if booking_status is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'received_payment_status': payment_status,
                        'allowed_payment_status': [
                            status
                            for status, _ in PAYMENT_TO_BOOKING_STATUSES.items()
                        ],
                    },
                    error_text='Mapping not found for Mollie payment status',
                )
        return PaymentToBookingStatusProtocol(
            payment_status=payment_status, booking_status=booking_status
        )
