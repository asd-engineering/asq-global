"""
backend.apps.account.signals.email_verified
"""

import http

from aiohttp import web

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.reflow import Flowable


class EmailVerified(Flowable):
    """
    AccountProtocol -> ( EmailVerified ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _verified_email: AccountProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = {'account': self._verified_email.account.model_dump()}
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
