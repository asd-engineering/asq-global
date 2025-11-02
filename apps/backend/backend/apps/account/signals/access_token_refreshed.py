"""
backend.apps.account.signals.access_token_refreshed
"""

import http

from aiohttp import web

from backend.apps.account.stores.protocols import RefreshedAccessTokenProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.reflow import Flowable


class AccessTokenRefreshed(Flowable):
    """
    RefreshedAccessTokenProtocol -> ( AccessTokenRefreshed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _refreshed_access_token: RefreshedAccessTokenProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """
        return (
            super().is_active()
            and self._refreshed_access_token.is_access_token_refreshed
        )

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response_data = {
            'access_token': self._refreshed_access_token.access_token,
            'refresh_token': self._refreshed_access_token.refresh_token,
        }
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
