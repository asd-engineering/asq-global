"""
backend.apps.invoice.extractors.extracted_invoice_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.invoice.extractors.protocols import (
    ExtractedInvoiceIdProtocol,
)
from backend.reflow import Flowable


class ExtractedInvoiceId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedInvoiceId ) -> ExtractedInvoiceIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedInvoiceIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        invoice_id = (
            request.get('invoice_id')
            or context.get('invoice_id')
            or request.get('input', {}).get('invoice_id')
        )

        return ExtractedInvoiceIdProtocol(invoice_id=invoice_id)
