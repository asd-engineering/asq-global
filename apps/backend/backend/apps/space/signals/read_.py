"""
backend.apps.space.signals.read_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.reflow import Flowable


class Read_(Flowable):
    """
    SpaceProtocol -> ( Read_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _space: SpaceProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._space.space.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
