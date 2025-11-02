"""
backend.apps.venue.stores.protocols
"""

from typing import List, Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.venue.models import VenueModel


@dataclass(config=ArbitraryValidationConfig)
class VenueProtocol:
    """
    Step-component output data type
    """

    venue: Optional[VenueModel]


@dataclass(config=ArbitraryValidationConfig)
class VenuesProtocol:
    """
    Step-component output data type
    """

    venues: List[VenueModel]
