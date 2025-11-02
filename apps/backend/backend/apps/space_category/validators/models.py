"""
backend.apps.space_category.validators.models
"""

from pydantic import BaseModel, PositiveInt


class SpaceCategoryInputModel(BaseModel):
    """
    Pydantic validation for Space Category input fields
    """

    category_id: PositiveInt
    has_mandatory: bool
