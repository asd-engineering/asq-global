"""
backend.apps.venue_feature.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt

from backend.apps.feature.types import FeatureTypes


class VenueFeatureModel(BaseModel):
    """
    Venue feature pydantic validation model
    """

    venue_id: PositiveInt
    feature_id: PositiveInt
    feature_type: FeatureTypes
    feature_name: str
    description: Optional[str] = None
