"""
backend.apps.location.validators.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt


class CitySeoInputModel(BaseModel):
    """
    Validation model for city SEO details update flow
    """

    city_id: PositiveInt
    h1: Optional[str] = None
    h2: Optional[str] = None
    description: Optional[str] = None
