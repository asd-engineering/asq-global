"""
backend.apps.payment.extractors.extracted_payment_fields
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.payment.extractors.protocols import (
    ExtractedPaymentFieldsProtocol,
)
from backend.reflow import Flowable


class ExtractedPaymentFields(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedPaymentFields
    ) -> ExtractedPaymentFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedPaymentFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """
        fields = self._graph_intro.request['input']
        return ExtractedPaymentFieldsProtocol(payment_fields=fields)
