"""
backend.apps.collection.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt


class CollectionModel(BaseModel):
    """
    Validation model for the organisation collection.
    """

    collection_id: PositiveInt
    collection_name: str
    image_id: Optional[PositiveInt] = None
    slug: str
    promo_text: Optional[str] = None
    about_us: Optional[str] = None
    website: Optional[str] = None
    has_public_page: bool
