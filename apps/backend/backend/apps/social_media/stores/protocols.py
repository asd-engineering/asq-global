"""
backend.apps.social_media.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.social_media.models import SocialMediaModel


@dataclass(config=ArbitraryValidationConfig)
class AllSocialMediaProtocol:
    """
    Step-component output data type
    """

    social_media: List[SocialMediaModel]
