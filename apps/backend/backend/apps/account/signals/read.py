"""
backend.apps.account.signals.read
"""

import http

from aiohttp import web

from backend.apps.base.protocols import GraphOutroProtocol, OutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.reflow import Flowable


class Read_(Flowable):
    """
    AccountProtocol -> ( Read_ ) -> OutroProtocol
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


class Read(Flowable):
    """
    AccountProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _account: AccountProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._account.account.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
