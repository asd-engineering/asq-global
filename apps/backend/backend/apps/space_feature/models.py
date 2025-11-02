"""
backend.apps.space_feature.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.feature.types import FeatureTypes


class SpaceFeatureModel(BaseModel):
    """
    Space feature validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    space_id: PositiveInt
    feature_id: PositiveInt
    feature_type: FeatureTypes
    feature_name: str
    description: Optional[str] = None
