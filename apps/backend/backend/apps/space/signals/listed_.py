"""
backend.apps.space.signals.listed_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space.stores.protocols import SpacesProtocol
from backend.reflow import Flowable


class Listed_(Flowable):
    """
    SpacesProtocol -> ( Listed_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _spaces: SpacesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [record.model_dump() for record in self._spaces.spaces]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
