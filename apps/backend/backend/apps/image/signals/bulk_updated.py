"""
backend.apps.image.signals.bulk_updated
"""

import http
from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.image.stores.protocols import (
    ImagesProtocol,
    BulkDeletedImagesProtocol,
)
from backend.reflow import Flowable


class BulkUpdated(Flowable):
    """
    BulkDeletedImagesProtocol |
    ImagesProtocol -> ( BulkUpdated ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _deleted_images: BulkDeletedImagesProtocol
    _bulk_linked_images: ImagesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        #  Just delete images without update is not possible.
        #  As we support approach to put image_ids with ordering on each update
        response_data = [
            record.model_dump() for record in self._bulk_linked_images.images
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
