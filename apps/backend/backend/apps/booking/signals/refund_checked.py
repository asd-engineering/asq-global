"""
backend.apps.booking.signals.refund_checked
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.validators.protocols import RefundPreparationProtocol
from backend.reflow import Flowable


class RefundChecked(Flowable):
    """
    RefundPreparationProtocol -> ( RefundChecked ) -> GraphOutroProtocol
    """

    # Inputs
    _refund_preparation: RefundPreparationProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response = {
            'is_available': self._refund_preparation.is_refunding_allowed,
            'refund_total': self._refund_preparation.refund_body.amount.value
            if self._refund_preparation.refund_body
            else 0.0,
            'refund_currency': self._refund_preparation.refund_body.amount.currency
            if self._refund_preparation.refund_body
            else None,
        }
        return GraphOutroProtocol(response=response, is_ready=True)
