"""
backend.apps.search.models
"""

from typing import List

from pydantic import BaseModel


class SearchSimilaritiesModel(BaseModel):
    """
    Pydantic validation model for found search request similarities
    """

    cities: List[str]
    regions: List[str]
    spaces: List[str]
    venues: List[str]
