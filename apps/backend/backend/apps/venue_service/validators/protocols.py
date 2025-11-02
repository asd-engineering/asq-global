"""
backend.apps.venue_service.validators.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.venue_service.models import VenueServiceModel


@dataclass(config=ArbitraryValidationConfig)
class CompletedBulkUpdatedVenueServicesProtocol:
    """
    Step-component output data type
    """

    venue_service_records: List[VenueServiceModel]
    are_updated: bool
    are_deleted: bool
