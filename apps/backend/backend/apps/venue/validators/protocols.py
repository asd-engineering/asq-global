"""
backend.apps.venue.validators.allowed_deleted_venue
"""

from pydantic.dataclasses import dataclass


@dataclass
class AllowedDeletedVenueProtocol:
    """
    Step-component output data type
    """

    is_allowed: bool
