"""
backend.apps.account.signals.phone_verified
"""

import http

from aiohttp import web

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.reflow import Flowable


class PhoneVerified(Flowable):
    """
    AccountProtocol -> ( PhoneVerified ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _verified_phone: AccountProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account = self._verified_phone.account

        response_data = {
            'detail': 'Account phone updated',
            'account': account.model_dump() if account else None,
        }
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
