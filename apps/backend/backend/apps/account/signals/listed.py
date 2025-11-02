"""
backend.apps.account.signals.listed
"""

from backend.apps.account.stores.protocols import AccountsProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    AccountsProtocol -> (
        Listed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _accounts: AccountsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            account.model_dump() for account in self._accounts.accounts
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
