"""
backend.apps.location.types
"""

import enum


class LocationType(str, enum.Enum):
    """
    Location types
    """

    CITY = 'CITY'
    REGION = 'REGION'
