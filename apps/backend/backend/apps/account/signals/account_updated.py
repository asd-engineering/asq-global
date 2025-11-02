"""
backend.apps.account.signals.account_updated
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.reflow import Flowable


class AccountUpdated(Flowable):
    """
    AccountProtocol -> ( AccountUpdated ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _updated_account: AccountProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._updated_account.account.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
