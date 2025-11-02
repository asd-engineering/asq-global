"""
backend.apps.chat.stores.prepared_space_visit_message
"""

from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.account.models import AccountModel
from backend.apps.chat.extractors.protocols import (
    ExtractedChatEventNameProtocol,
)
from backend.apps.chat.models import ChatMessageModel
from backend.apps.chat.stores.protocols import (
    ChatProtocol,
    ChatMessageProtocol,
)
from backend.apps.chat.types import ChatMessageType
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.main.logging import logger
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.i18n.translator import t


class PreparedSpaceVisitMessage(Flowable, SQLReadingMixin):
    """
    ExtractedChatEventNameProtocol |
    ChatProtocol |
    DBConnectedProtocol
    ExtractedSpaceIdProtocol -> ( PreparedSpaceVisitMessage ) -> ChatMessageProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/chat/queries/get_space_visit_request_details.sql'
    )

    # Inputs
    _chat: ChatProtocol
    _db_connected: DBConnectedProtocol
    _extracted_chat_event_name: ExtractedChatEventNameProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> ChatMessageProtocol:
        """
        Producing strongly typed output for other step-components
        """

        chat = self._chat.chat_record if self._chat else None
        chat_event_name = self._extracted_chat_event_name.event_name
        account: AccountModel = self._request['account']
        locale = account.locale

        if (
            not chat
            or chat_event_name != ChatMessageType.SPACE_VISIT_REQUESTED
            or not self._extracted_space_id.space_id
        ):
            return ChatMessageProtocol(
                chat=chat,
                message=None,
                is_message_sent=False,
            )

        sql_values = self._prepare_sql_values()

        try:
            space_details = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        try:
            message_text = t(
                locale,
                'chat',
                'chat.prepared_messages.space_visit_requested.text',
            )  # translated and prepared message text
            message_text = message_text.format(
                host_first_name=space_details.get('contact_name', ''),
            )
        except Exception as exc:
            logger.warning(exc)
            message_text = ''

        message = {
            'text': message_text,
            'message_type': chat_event_name,
            'space': dict(space_details),
        }

        return ChatMessageProtocol(
            chat=chat,
            message=ChatMessageModel(**message),
            is_message_sent=False,
        )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('s.space_id') == funcs.cast(
            self._extracted_space_id.space_id, 'int'
        )

        return {
            'where': where_clause,
        }
