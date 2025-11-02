"""
backend.apps.chat.stores.updated_chat_avatar
"""

from stream_chat import StreamChatAsync

from backend.apps.chat.stores.protocols import UpdatedChatAvatarProtocol
from backend.apps.image.stores.protocols import ImageProtocol
from backend.apps.image.types import ImageEntityTypes
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedChatAvatar(Flowable):
    """
    ImageProtocol -> ( UpdatedChatAvatar ) -> UpdatedChatAvatarProtocol
    """

    # Inputs
    _created_image: ImageProtocol

    async def output(self) -> UpdatedChatAvatarProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account = self._request.get('account')
        image = self._created_image.image

        if image.entity_type != ImageEntityTypes.ACCOUNT:
            return UpdatedChatAvatarProtocol(is_updated=False)

        users = [
            {
                'id': account.chat_user_id,
                'avatar_link': image.image_url,
            }
        ]

        if not settings.CHAT_DISABLED:
            try:
                async with StreamChatAsync(
                    api_key=settings.STREAM_API_KEY,
                    api_secret=settings.STREAM_API_SECRET,
                ) as chat_client:
                    await chat_client.upsert_users(users)
            except Exception as exc:
                logger.error(str(exc))
                raise exceptions.FailedServiceCallError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc

        return UpdatedChatAvatarProtocol(is_updated=True)
