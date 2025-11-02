"""
backend.apps.calendar.types
"""

import enum


class CalendarNotificationType(str, enum.Enum):
    """
    Calendar notifications types
    """

    CHANGE = 'change'
    PROFILE_DISCONNECTED = 'profile_disconnected'
    VERIFICATION = 'verification'


class CalendarProviderType(str, enum.Enum):
    """
    Calendar provider types supported by the external API
    """

    APPLE = 'apple'
    EXCHANGE = 'exchange'
    GOOGLE = 'google'
    OFFICE_365 = 'office365'
    OUTLOOK = 'live_connect'
