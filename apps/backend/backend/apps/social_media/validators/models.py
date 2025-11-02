"""
backend.apps.social_media.validators.models
"""

from pydantic import BaseModel, PositiveInt

from backend.apps.base.validators.annotated_validators import AnyUrlToStr


class SocialMediaInputModel(BaseModel):
    """
    Base validation model for the organization social media input.
    """

    social_media_id: PositiveInt
    social_media_link: AnyUrlToStr
