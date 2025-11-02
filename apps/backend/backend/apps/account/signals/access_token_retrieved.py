"""
backend.apps.account.signals.access_token_retrieved
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.reflow import Flowable


class AccessTokenRetrieved_(Flowable):
    """
    AccountProtocol -> ( AccessTokenRetrieved_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _account: AccountProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._account.account.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)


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

        account = self._account.account
        response = account.model_dump() if account else {}
        return GraphOutroProtocol(response=response, is_ready=True)
