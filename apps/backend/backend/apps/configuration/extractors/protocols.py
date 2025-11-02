"""
backend.apps.configuration.extractors.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass


@dataclass
class ExtractedConfigurationIdsToDeleteProtocol:
    """
    Step-component output type
    """

    configuration_ids_to_delete: List[int]
