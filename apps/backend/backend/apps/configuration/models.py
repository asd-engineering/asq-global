"""
backend.apps.configuration.models
"""

from pydantic import BaseModel, PositiveInt, ConfigDict
from backend.apps.configuration.types import ConfigurationTypes


class ConfigurationModel(BaseModel):
    """
    Configuration pydantic validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    configuration_id: PositiveInt
    configuration_type: ConfigurationTypes
