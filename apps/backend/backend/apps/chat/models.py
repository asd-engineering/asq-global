"""
backend.apps.chat.models
"""

from typing import Optional, Any, Dict

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.chat.types import ChatType, ChatMessageType


class ChatModel(BaseModel):
    """
    Chat validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    chat_id: PositiveInt
    chat_type: ChatType
    channel_id: str
    organisation_id: int
    customer_id: PositiveInt
    entity_id: int
    is_deleted: bool = False


class ChatMessageModel(BaseModel):
    """
    Chat message validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    text: str
    message_type: Optional[ChatMessageType] = None
    space: Optional[Dict[str, Any]] = None
