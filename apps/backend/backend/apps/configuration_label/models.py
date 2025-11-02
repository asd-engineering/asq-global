"""
backend.apps.configuration_label.models
"""

from pydantic import BaseModel, PositiveInt


class ConfigurationLabelModel(BaseModel):
    """
    Configuration label validation model
    """

    configuration_id: PositiveInt
    label_id: PositiveInt
