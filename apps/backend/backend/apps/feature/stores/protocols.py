"""
backend.apps.feature.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.feature.models import FeatureModel


@dataclass(config=ArbitraryValidationConfig)
class FeaturesProtocol:
    """
    Step-component output type
    """

    features: List[FeatureModel]
