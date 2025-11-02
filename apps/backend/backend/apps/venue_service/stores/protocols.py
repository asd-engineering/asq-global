"""
backend.apps.venue_service.stores.protocols
"""

from typing import List

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.venue_service.models import VenueServiceModel


@dataclass
class VenueServiceProtocol:
    """
    Step-component output type
    """

    venue_service: VenueServiceModel


@dataclass
class VenueServicesProtocol:
    """
    Step-component output type
    """

    venue_services: List[VenueServiceModel]


@dataclass
class BulkDeletedVenueServicesProtocol:
    """
    Step-component output type
    """

    are_deleted: bool
    deleted_ids: List[PositiveInt]


@dataclass
class EnsuredVenueServiceIdProtocol:
    """
    Step-component output type
    """

    venue_service_id: PositiveInt
