"""
backend.apps.image.signals.bulk_linked_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.reflow import Flowable


class BulkLinked_(Flowable):
    """
    ImagesProtocol -> ( BulkLinked_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _linked_images: ImagesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump() for record in self._linked_images.images
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
