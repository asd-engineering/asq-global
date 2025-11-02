"""
backend.apps.payment.mappings.payment_to_order_item_status
"""

from backend.apps.order_item.types import OrderItemStatuses
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderItemStatusProtocol,
)
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


PAYMENT_TO_ORDER_ITEM_STATUSES = {
    'open': OrderItemStatuses.PENDING.value,
    'canceled': OrderItemStatuses.PENDING.value,
    'pending': OrderItemStatuses.PAYMENT_PROCESSING.value,
    'authorized': OrderItemStatuses.PENDING.value,
    'expired': OrderItemStatuses.PENDING.value,
    'failed': OrderItemStatuses.PENDING.value,
    'paid': OrderItemStatuses.PAID.value,
}


class PaymentToOrderItemStatus(Flowable):
    """
    PaymentInfoProtocol -> (
        PaymentToOrderItemStatus
    ) -> PaymentToOrderItemStatusProtocol
    """

    # Inputs
    _payment_info: PaymentInfoProtocol

    async def output(self) -> PaymentToOrderItemStatusProtocol:
        """
        Producing strongly typed output for other step-components
        """
        payment_status = self._payment_info.payment_status
        order_item_status = PAYMENT_TO_ORDER_ITEM_STATUSES.get(payment_status)

        if self._payment_info.is_refund:
            order_item_status = None
        elif order_item_status is None:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'received_payment_status': payment_status,
                    'allowed_payment_status': [
                        status
                        for status, _ in PAYMENT_TO_ORDER_ITEM_STATUSES.items()
                    ],
                },
                error_text='Mapping not found for Mollie payment status',
            )

        return PaymentToOrderItemStatusProtocol(
            payment_status=payment_status,
            order_item_status=order_item_status,
        )
