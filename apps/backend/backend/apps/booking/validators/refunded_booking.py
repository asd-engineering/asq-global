"""
backend.apps.booking.validators.refund_booking
"""

import sys

from backend.apps.booking.validators.protocols import (
    RefundPreparationProtocol,
    RefundBookingProtocol,
)
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.payment.stores.protocols import PaymentServiceProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class RefundBooking(Flowable):
    """
    PaymentServiceProtocol |
    RefundPreparationProtocol |
    InvoiceProtocol -> (
        RefundBooking
    ) -> RefundBookingProtocol
    """

    # Inputs
    _created_invoice: InvoiceProtocol
    _payment_service: PaymentServiceProtocol
    _refund_preparation: RefundPreparationProtocol

    async def output(self) -> RefundBookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        is_refunding_allowed = self._refund_preparation.is_refunding_allowed
        if not is_refunding_allowed:
            return RefundBookingProtocol(
                is_refund_finished=False, refund_id=None, refunded_total=0.0
            )

        payment_id = self._refund_preparation.payment_id
        refund_body = self._refund_preparation.refund_body
        refunded_total = float(refund_body.amount.value)

        refund_id = 'tr_WDqYK6vllh'  # for cypress tests only
        if not settings.TEST_MODE or 'pytest' in sys.modules:
            # run real refunds only in production or in pytest (for pytest Mollie client is mocked)
            try:
                payment = self._payment_service.client.payments.get(payment_id)
                refund = payment.refunds.create(data=refund_body.dict())
            except Exception as exc:
                logger.error(str(exc))
                raise exceptions.FailedServiceCallError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                refund_id = refund.id

        return RefundBookingProtocol(
            is_refund_finished=True,
            refund_id=refund_id,
            refunded_total=refunded_total,
        )
