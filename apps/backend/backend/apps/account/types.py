"""
backend.apps.account.types
"""

import enum


class LocaleType(str, enum.Enum):
    """
    Account locale types
    """

    EN = 'EN'
    NL = 'NL'


class UserRoleStates(str, enum.Enum):
    """
    Role states of the user
    """

    BOOKER = 'BOOKER'
    VENDOR = 'VENDOR'


class PhoneUsageType(str, enum.Enum):
    """
    Role states of the user
    """

    LOGIN = 'LOGIN'
    GENERAL = 'GENERAL'


class AuthFlow(str, enum.Enum):
    """
    User authentication flow types
    """

    LOGIN = 'LOGIN'
    SIGNUP = 'SIGNUP'


class UserEventPermissionType(str, enum.Enum):
    """
    User event permission types
    """

    ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC = (
        'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC'
    )
    ALLOWED_TO_SET_SPACE_BOOKING_TYPES = 'ALLOWED_TO_SET_SPACE_BOOKING_TYPES'
    ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR = (
        'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR'
    )


class SocialNetworkType(enum.Enum):
    """
    Types of the social networks supported by the login flow
    """

    FACEBOOK = 'facebook'
    GOOGLE = 'google'
    LINKEDIN = 'linkedin'
