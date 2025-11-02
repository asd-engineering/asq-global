"""
backend.apps.category.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.category.models import CategoryModel


@dataclass(config=ArbitraryValidationConfig)
class CategoriesProtocol:
    """
    Step-component output type
    """

    categories: List[CategoryModel]
