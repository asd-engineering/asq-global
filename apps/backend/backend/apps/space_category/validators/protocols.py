"""
backend.apps.space_category.validators.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.space_category.validators.models import (
    SpaceCategoryInputModel,
)


@dataclass
class ValidSpaceCategoriesFieldsProtocol:
    """
    Step-component output data type
    """

    space_category_fields: List[SpaceCategoryInputModel]
