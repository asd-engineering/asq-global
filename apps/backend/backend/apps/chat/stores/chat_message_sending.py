"""
backend.apps.chat.stores.chat_message_sending
"""

from stream_chat import StreamChatAsync

from backend.apps.account.models import AccountModel
from backend.apps.chat.stores.protocols import ChatMessageProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions


class ChatMessage(Flowable):
    """
    ChatMessageProtocol -> ( ChatMessage ) -> ChatMessageProtocol
    """

    # Inputs
    _chat_message: ChatMessageProtocol

    async def output(self) -> ChatMessageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        chat = self._chat_message.chat
        message = self._chat_message.message
        is_sent = self._chat_message.is_message_sent

        if all(
            [
                not settings.CHAT_DISABLED,
                not is_sent,
                chat,
                message,
            ]
        ):
            account: AccountModel = self._request.get('account')
            chat_user_id = str(account.chat_user_id)

            try:
                async with StreamChatAsync(
                    api_key=settings.STREAM_API_KEY,
                    api_secret=settings.STREAM_API_SECRET,
                ) as chat_client:
                    channel = chat_client.channel(
                        channel_type=chat.chat_type.lower(),
                        channel_id=chat.channel_id,
                    )

                    await channel.send_message(
                        message=message.model_dump(), user_id=chat_user_id
                    )
            except Exception as exc:
                logger.error(str(exc))
                raise exceptions.FailedServiceCallError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                is_sent = True

        return ChatMessageProtocol(
            chat=chat,
            message=message,
            is_message_sent=is_sent,
        )
