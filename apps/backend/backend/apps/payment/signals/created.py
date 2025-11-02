"""
backend.apps.payment.signals.created
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.payment.stores.protocols import (
    PaymentLinkProtocol,
    UpdatedPaymentDeadlineProtocol,
)
from backend.reflow import Flowable


class Created(Flowable):
    """
    PaymentLinkProtocol |
    UpdatedPaymentDeadlineProtocol -> -> ( Created ) -> GraphOutroProtocol
    """

    # Inputs
    _created_payment_link: PaymentLinkProtocol
    _updated_payment_deadline: UpdatedPaymentDeadlineProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {'payment_link': self._created_payment_link.link}
        return GraphOutroProtocol(response=response, is_ready=True)
