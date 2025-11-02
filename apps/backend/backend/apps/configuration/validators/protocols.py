"""
backend.apps.configuration.validators.protocols
"""

from typing import List

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass


@dataclass
class ValidConfigurationIdsToDeleteProtocol:
    """
    Step-component output data type
    """

    configuration_ids_to_delete: List[PositiveInt]
