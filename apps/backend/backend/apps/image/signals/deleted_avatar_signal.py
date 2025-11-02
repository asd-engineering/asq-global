"""
backend.apps.image.signals.deleted_avatar_signal
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.image.stores.protocols import BulkDeletedImagesProtocol
from backend.reflow import Flowable


class DeletedAvatarSignal(Flowable):
    """
    BulkDeletedImagesProtocol -> ( DeletedAvatarSignal ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.NO_CONTENT

    # Inputs
    _deleted_images: BulkDeletedImagesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = web.json_response(status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
