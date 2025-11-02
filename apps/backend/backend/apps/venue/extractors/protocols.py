"""
backend.apps.venue.extractors.protocols
"""

from typing import Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.venue.validators.models import (
    VenueUpdateInputModel,
    VenueInputModel,
)


@dataclass
class ExtractedVenueIdProtocol:
    """
    Step-component output data type
    """

    venue_id: Optional[PositiveInt]


@dataclass
class ExtractedVenueCreationFieldsProtocol:
    """
    Step-component output data type
    """

    venue_fields: VenueInputModel


@dataclass
class ExtractedVenueUpdatingFieldsProtocol:
    """
    Step-component output data type
    """

    venue_fields: VenueUpdateInputModel
