"""
backend.apps.venue_service.extractors.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass
from pydantic import PositiveInt

from backend.apps.venue_service.validators.models import (
    VenueServiceInputModel,
    VenueServiceUpdateInputModel,
)


@dataclass
class ExtractedVenueServiceIdProtocol:
    """
    Step-component output type
    """

    venue_service_id: PositiveInt


@dataclass
class ExtractedVenueServicesToCreateProtocol:
    """
    Step-component output type
    """

    venue_service_fields: List[VenueServiceInputModel]


@dataclass
class ExtractedVenueServicesToUpdateProtocol:
    """
    Step-component output type
    """

    venue_service_fields: List[VenueServiceUpdateInputModel]


@dataclass
class ExtractedVenueServicesToDeleteIdsProtocol:
    """
    Step-component output type
    """

    venue_services_to_delete_ids: List[PositiveInt]
