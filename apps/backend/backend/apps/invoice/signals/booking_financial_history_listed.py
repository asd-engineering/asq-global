"""
backend.apps.invoice.signals.booking_financial_history_listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.invoice.stores.protocols import InvoicesProtocol
from backend.reflow import Flowable


class BookingFinancialHistoryListed(Flowable):
    """
    InvoicesProtocol -> (
        BookingFinancialHistoryListed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _all_invoices: InvoicesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            invoice.model_dump() for invoice in self._all_invoices.invoices
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
