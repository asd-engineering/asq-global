"""
backend.apps.chat.types
"""

import enum


class ChatMessageType(enum.Enum):
    """
    Enum for chat message types
    """

    DISPUTE = 'DISPUTE'
    REVIEW = 'REVIEW'
    SYSTEM = 'SYSTEM'
    SPACE_VISIT_REQUESTED = 'SPACE_VISIT_REQUESTED'


class ChatType(enum.Enum):
    """
    Enum for chat conversation types
    """

    BOOKING: str = 'BOOKING'
    SPACE: str = 'SPACE'
    SUPPORT: str = 'SUPPORT'
    VENUE: str = 'VENUE'


class ChatUserRole(enum.Enum):
    """
    Enum for chat conversation types
    """

    ADMIN = 'admin'
    CUSTOMER = 'customer'
    HOST = 'host'
