"""
backend.apps.feature.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, Field, ConfigDict

from backend.apps.feature.types import FeatureTypes


class FeatureModel(BaseModel):
    """
    The feature validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    feature_id: PositiveInt
    feature_type: FeatureTypes
    feature_name: str = Field(max_length=40)
    description: Optional[str] = None
