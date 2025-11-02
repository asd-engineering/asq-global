"""
backend.apps.space_feature.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.space_feature.models import SpaceFeatureModel


@dataclass(config=ArbitraryValidationConfig)
class SpaceFeaturesProtocol:
    """
    Typify the output data of the step-component
    """

    space_features: List[SpaceFeatureModel]
