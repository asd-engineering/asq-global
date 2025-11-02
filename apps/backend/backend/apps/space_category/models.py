"""
backend.apps.space_category.models
"""

from pydantic import PositiveInt

from backend.apps.category.models import CategoryModel


class SpaceCategoryModel(CategoryModel):
    """
    Space category validation model
    """

    space_id: PositiveInt
    has_mandatory: bool
