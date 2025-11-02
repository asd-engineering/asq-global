"""
backend.apps.venue.types
"""

import enum


class VenueType(str, enum.Enum):
    """
    Venue types
    """

    BUSINESS = 'BUSINESS'
    SOCIAL = 'SOCIAL'
