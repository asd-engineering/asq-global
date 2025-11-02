"""
backend.apps.image.signals.created
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.chat.stores.protocols import UpdatedChatAvatarProtocol
from backend.apps.image.stores.protocols import ImageProtocol
from backend.reflow import Flowable


class Created(Flowable):
    """
    ImageProtocol |
    UpdatedChatAvatarProtocol -> ( Created ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _created_image: ImageProtocol
    _updated_chat_avatar: UpdatedChatAvatarProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        image = self._created_image.image
        response_data = image.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
