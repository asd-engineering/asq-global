"""
backend.apps.venue_feature.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.venue_feature.models import VenueFeatureModel


@dataclass
class BulkDeletedVenueFeaturesProtocol:
    """
    Step-component output data type
    """

    are_deleted: bool


@dataclass(config=ArbitraryValidationConfig)
class VenueFeaturesProtocol:
    """
    Typify the output data of the step-component
    """

    venue_features: List[VenueFeatureModel]
