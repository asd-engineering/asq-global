"""
backend.apps.space.types
"""

import enum


class SpaceBookingTypes(str, enum.Enum):
    """
    Space booking types
    """

    DIRECT = 'DIRECT'
    MANUAL = 'MANUAL'
