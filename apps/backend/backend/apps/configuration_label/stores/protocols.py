"""
backend.apps.configuration_label.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.configuration_label.models import ConfigurationLabelModel


@dataclass(config=ArbitraryValidationConfig)
class ConfigurationLabelsProtocol:
    """
    Step-component output data type
    """

    configuration_labels: List[ConfigurationLabelModel]
