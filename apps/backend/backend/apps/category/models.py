"""
backend.apps.category.models
"""

from typing import Optional, List

from pydantic import BaseModel, PositiveInt


class CategoryJsonModel(BaseModel):
    """
    E.g.: {
        'mandatory_facilities': [1, 2, 3],
        'recommended_facilities': [4, 5]
    }
    """

    mandatory_facilities: Optional[List[PositiveInt]] = None
    recommended_facilities: Optional[List[PositiveInt]] = None


class CategoryModel(BaseModel):
    """
    Category validation model
    """

    category_id: PositiveInt
    category_name: str
    category_description: Optional[str] = None
    category_json: Optional[CategoryJsonModel] = None
