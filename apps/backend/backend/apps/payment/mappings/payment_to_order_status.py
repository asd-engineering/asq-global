"""
backend.apps.payment.mappings.payment_to_order_status
"""

from backend.apps.order.types import OrderStatusTypes, OrderStateTypes
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderStatusProtocol,
)
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


PAYMENT_TO_ORDER_STATUSES = {
    'open': (OrderStatusTypes.PENDING, OrderStateTypes.PAYMENT_PENDING),
    'canceled': (OrderStatusTypes.PENDING, OrderStateTypes.PAYMENT_FAILED),
    'pending': (
        OrderStatusTypes.PAYMENT_PROCESSING,
        OrderStateTypes.PAYMENT_PROCESSING,
    ),
    'authorized': (OrderStatusTypes.PENDING, OrderStateTypes.PAYMENT_PENDING),
    'expired': (OrderStatusTypes.PENDING, OrderStateTypes.PAYMENT_FAILED),
    'failed': (OrderStatusTypes.PENDING, OrderStateTypes.PAYMENT_FAILED),
    'paid': (OrderStatusTypes.PAID, OrderStateTypes.PAID),
}


class PaymentToOrderStatus(Flowable):
    """
    PaymentInfoProtocol -> (
        PaymentToOrderStatus
    ) -> PaymentToOrderStatusProtocol
    """

    # Inputs
    _payment_info: PaymentInfoProtocol

    async def output(self) -> PaymentToOrderStatusProtocol:
        """
        Producing strongly typed output for other step-components
        """

        payment_status = self._payment_info.payment_status

        if self._payment_info.is_refund:
            mapped_values = (None, None)
        else:
            mapped_values = PAYMENT_TO_ORDER_STATUSES.get(payment_status)

            if mapped_values is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'received_payment_status': payment_status,
                        'allowed_payment_status': [
                            status
                            for status, _ in PAYMENT_TO_ORDER_STATUSES.items()
                        ],
                    },
                    error_text='Mapping not found for Mollie payment status',
                )

        order_status = mapped_values[0]
        order_state = mapped_values[1]

        return PaymentToOrderStatusProtocol(
            payment_status=payment_status,
            order_status=order_status,
            order_state=order_state,
        )
