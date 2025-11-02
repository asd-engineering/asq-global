"""
backend.apps.collection_social_media.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.collection_social_media.models import (
    CollectionSocialMediaModel,
)


@dataclass(config=ArbitraryValidationConfig)
class AllCollectionSocialMediaProtocol:
    """
    Step-component output data type
    """

    social_media: List[CollectionSocialMediaModel]
