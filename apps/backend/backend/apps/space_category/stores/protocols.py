"""
backend.apps.space_category.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.space_category.models import SpaceCategoryModel


@dataclass(config=ArbitraryValidationConfig)
class SpaceCategoriesProtocol:
    """
    Step-component output data type
    """

    space_categories: List[SpaceCategoryModel]
