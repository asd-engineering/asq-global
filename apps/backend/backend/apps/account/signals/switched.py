"""
backend.apps.account.signals.switched
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.reflow import Flowable


class Switched(Flowable):
    """
    AccountProtocol -> ( Switched ) -> GraphOutroProtocol
    """

    # Inputs
    _updated_account: AccountProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._updated_account.account.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
