"""
backend.apps.account.signals.auth_token_deleted
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.reflow import Flowable


class AuthTokenDeleted(Flowable):
    """
    AccountProtocol -> ( AuthTokenDeleted ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _account: AccountProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account_id = (
            self._account.account.account_id if self._account.account else None
        )
        response_data = {'account_id': account_id}
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
