"""
backend.apps.configuration.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.configuration.models import ConfigurationModel


@dataclass(config=ArbitraryValidationConfig)
class ConfigurationsProtocol:
    """
    Step-component output type
    """

    configurations: List[ConfigurationModel]
