"""
backend.apps.account.signals.auth_token_retrieved
"""

import http

from aiohttp import web

from backend.apps.account.stores.protocols import AuthTokenProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.main import settings
from backend.reflow import Flowable


class AuthTokenRetrieved(Flowable):
    """
    AuthTokenProtocol -> ( AuthTokenRetrieved ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _auth_token: AuthTokenProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._auth_token.data_for_auth

        if not settings.DEBUG or settings.DEBUG == 'false':
            response_data.pop('token', None)
            response_data.pop('code', None)

        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
