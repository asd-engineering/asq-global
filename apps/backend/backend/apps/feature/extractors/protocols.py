"""
backend.apps.feature.extractors.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass


@dataclass
class ExtractedFeatureIdsProtocol:
    """
    Typify the output data of the step-component
    """

    feature_ids: List[int]


@dataclass
class ExtractedFeatureIdsToDeleteProtocol:
    """
    Step-component output type
    """

    feature_ids_to_delete: List[int]
