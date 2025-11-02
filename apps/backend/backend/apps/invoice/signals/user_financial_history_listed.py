"""
backend.apps.invoice.signals.user_financial_history_listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.invoice.stores.protocols import FinanceHistoryProtocol
from backend.reflow import Flowable


class UserFinancialHistoryListed(Flowable):
    """
    FinanceHistoryProtocol -> (
        UserFinancialHistoryListed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _finance_history: FinanceHistoryProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response = [
            finance_history.model_dump()
            for finance_history in self._finance_history.finance_history
        ]

        return GraphOutroProtocol(response=response, is_ready=True)
