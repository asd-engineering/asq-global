"""
backend.apps.admin.signals.access_token_retrieved
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.reflow import Flowable


class AccessTokenRetrieved(Flowable):
    """
    AccountProtocol -> ( AccessTokenRetrieved ) -> GraphOutroProtocol
    """

    # Inputs
    _account: AccountProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._account.account.model_dump()
        return GraphOutroProtocol(response=response_data, is_ready=True)
