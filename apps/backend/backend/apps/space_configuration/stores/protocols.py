"""
backend.apps.space_configuration.stores.protocols
"""

from typing import List

from pydantic import Field
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.space_configuration.models import SpaceConfigurationModel


@dataclass(config=ArbitraryValidationConfig)
class SpaceConfigurationsProtocol:
    """
    Step-component output data type
    """

    space_configurations: List[SpaceConfigurationModel] = Field(min_items=1)


@dataclass
class BulkDeletedSpaceConfigurationsProtocol:
    """
    Step-component output data type
    """

    are_deleted: bool
