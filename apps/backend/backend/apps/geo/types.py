"""
backend.apps.geo.types
"""

import enum


class PlacesStatusType(str, enum.Enum):
    """
    Status of the request to the Google Places API
    """

    OK = 'OK'
    ZERO_RESULTS = 'ZERO_RESULTS'
    INVALID_REQUEST = 'INVALID_REQUEST'
    OVER_QUERY_LIMIT = 'OVER_QUERY_LIMIT'
    REQUEST_DENIED = 'REQUEST_DENIED'
    UNKNOWN_ERROR = 'UNKNOWN_ERROR'
