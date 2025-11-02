"""
backend.apps.image.signals.read
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.image.stores.protocols import ImageProtocol
from backend.reflow import Flowable


class Read_(Flowable):
    """
    ImageProtocol -> ( Read_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _image: ImageProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._image.image.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)


class Read(Flowable):
    """
    ImageProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _image: ImageProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        image = self._image.image
        response = image.model_dump() if image else {}
        return GraphOutroProtocol(response=response, is_ready=True)
