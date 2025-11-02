"""
backend.apps.account.signals.deleted
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.account.stores.protocols import (
    UserDataDeletionProtocol,
    AccountProtocol,
)
from backend.reflow import Flowable


class Deleted(Flowable):
    """
    UserDataDeletionProtocol -> ( Deleted ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _user_data_deletion: UserDataDeletionProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = {
            'url': self._user_data_deletion.url,
            'confirmation_code': self._user_data_deletion.confirmation_code,
        }
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)


class DeletedAccountSignal(Flowable):
    """
    AccountProtocol -> ( DeletedAccountSignal ) -> GraphOutroProtocol
    """

    # Inputs
    _account: AccountProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = (
            self._account.account.model_dump() if self._account.account else {}
        )
        return GraphOutroProtocol(response=response, is_ready=True)
