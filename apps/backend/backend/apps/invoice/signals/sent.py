"""
backend.apps.invoice.signals.sent

"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.invoice.stores.protocols import DocumentSendingProtocol
from backend.reflow import Flowable


class InvoiceSent(Flowable):
    """
    DocumentSendingProtocol -> ( InvoiceSent ) -> GraphOutroProtocol
    """

    # Inputs
    _invoice_sending_protocol: DocumentSendingProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return GraphOutroProtocol(response={'result': 'OK'}, is_ready=True)
