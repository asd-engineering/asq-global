"""
backend.apps.chat.stores.protocols
"""

from typing import List, Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.chat.models import ChatModel, ChatMessageModel


@dataclass
class ChatMessageProtocol:
    """
    Step-component output data type
    """

    chat: Optional[ChatModel]
    message: Optional[ChatMessageModel]
    is_message_sent: bool


@dataclass
class CreatedChatTokensProtocol:
    """
    Step-component output data type
    """

    are_tokens_created: bool


@dataclass(config=ArbitraryValidationConfig)
class ChatProtocol:
    """
    Step-component output data type
    """

    chat_record: Optional[ChatModel]


@dataclass
class SyncedChatPartiesProtocol:
    """
    Step-component output data type
    """

    user_ids: List[str]
    are_synced: bool


@dataclass
class UpdatedChatAvatarProtocol:
    """
    Step-component output data type
    """

    is_updated: bool


@dataclass
class UpdatedChatParticipantsProtocol:
    """
    Step-component output data type
    """

    are_updated: bool
