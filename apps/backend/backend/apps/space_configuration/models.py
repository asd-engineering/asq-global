"""
backend.apps.space_configuration.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.configuration.types import ConfigurationTypes


class SpaceConfigurationModel(BaseModel):
    """
    Space configuration validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    space_id: PositiveInt
    configuration_id: PositiveInt
    is_default: bool
    configuration_price: Optional[float] = None
    min_guests: int
    max_guests: int
    configuration_type: ConfigurationTypes
