"""
backend.apps.feature.validators.protocols
"""

from typing import List

from pydantic import PositiveInt, Field
from pydantic.dataclasses import dataclass


@dataclass
class ValidFeatureIdsProtocol:
    """
    Typify the output data of the step-component
    """

    feature_ids: List[PositiveInt] = Field(min_items=1)


@dataclass
class ValidFeatureIdsToDeleteProtocol:
    """
    Step-component output data type
    """

    feature_ids_to_delete: List[PositiveInt]
