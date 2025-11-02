"""
backend.apps.payment.stores.payment_info
"""

from backend.apps.payment.extractors.protocols import (
    ExtractedPaymentTokenProtocol,
)
from backend.apps.payment.stores.protocols import (
    PaymentServiceProtocol,
    PaymentInfoProtocol,
)
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class PaymentInfo(Flowable):
    """
    PaymentServiceProtocol |
    ExtractedPaymentTokenProtocol -> (
        PaymentInfo
    ) -> PaymentInfoProtocol
    """

    # Inputs
    _extracted_payment_token: ExtractedPaymentTokenProtocol
    _payment_service: PaymentServiceProtocol

    async def output(self) -> PaymentInfoProtocol:
        """
        Producing strongly typed output for other step-components
        """

        token = self._extracted_payment_token.token

        try:
            payment = self._payment_service.client.payments.get(token)
        except Exception as exc:
            logger.error(str(exc))
            raise exceptions.FailedServiceCallError(
                error_type=exceptions.ErrorTypes.SYSTEM,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            order_id = payment.get('metadata', {}).get('order_id')
            order_id = int(order_id)
            booking_id = payment.get('metadata', {}).get('booking_id')
            booking_id = int(booking_id)
            payment_amount = payment.get('amount', {}).get('value', 0.0)
            refund_amount = payment.get('amountRefunded', {}).get('value', 0.0)
            payment_status = payment.get('status')
            is_refund = float(refund_amount) > 0.0

        return PaymentInfoProtocol(
            order_id=order_id,
            booking_id=booking_id,
            payment_status=payment_status,
            total_paid=payment_amount,
            is_refund=is_refund,
        )
