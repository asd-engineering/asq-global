"""
backend.apps.collection_social_media.models
"""

from backend.apps.social_media.models import SocialMediaModel


class CollectionSocialMediaModel(SocialMediaModel):
    """
    Validation model for organisation social media.
    """

    social_media_link: str
