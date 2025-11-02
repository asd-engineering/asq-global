"""
backend.apps.social_media.models
"""

from pydantic import BaseModel, PositiveInt


class SocialMediaModel(BaseModel):
    """
    Validation model for social media.
    """

    social_media_id: PositiveInt
    social_media_name: str
    label_id: PositiveInt
