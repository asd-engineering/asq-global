"""
backend.apps.chat.extractors.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.chat.types import ChatMessageType


@dataclass
class ExtractedChatEventNameProtocol:
    """
    Step-component output type
    """

    event_name: Optional[ChatMessageType]
