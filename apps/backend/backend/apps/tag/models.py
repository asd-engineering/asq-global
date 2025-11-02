"""
backend.apps.tag.models
"""

from pydantic import BaseModel, PositiveInt


class TagModel(BaseModel):
    """
    Venue tag pydantic validation model
    """

    tag_id: PositiveInt
    importance: PositiveInt
    nl: str
    en: str
