"""
backend.apps.collection.validators
"""

from typing import List, Optional

from pydantic import BaseModel, Field, PositiveInt

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    AnyUrlToStr,
)
from backend.apps.social_media.validators.models import SocialMediaInputModel


class CollectionInputModel(BaseModel):
    """
    Validation model for the collection update details.
    """

    name: Optional[SanitizedStr] = Field(None, max_length=100)
    about_us: Optional[str] = Field(None, max_length=500)
    image_id: PositiveInt
    collection_id: int
    promo_text: Optional[str] = None
    social_media: Optional[List[SocialMediaInputModel]] = None
    website: Optional[AnyUrlToStr] = None
    has_public_page: bool
