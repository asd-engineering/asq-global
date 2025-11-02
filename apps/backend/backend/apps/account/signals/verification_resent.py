"""
backend.apps.account.signals.verification_resent
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.account.stores.protocols import ResentVerificationProtocol
from backend.reflow import Flowable


class VerificationResent(Flowable):
    """
    ResentVerificationProtocol -> ( VerificationResent ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _resent_verification: ResentVerificationProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return (
            super().is_active()
            and self._resent_verification.is_verification_resent
        )

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = {'detail': 'Ok'}
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
