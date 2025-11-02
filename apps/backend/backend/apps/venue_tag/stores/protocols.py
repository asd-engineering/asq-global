"""
backend.apps.venue_tag.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.venue_tag.models import VenueTagModel


@dataclass(config=ArbitraryValidationConfig)
class VenueTagsProtocol:
    """
    Typify the output data of the step-component
    """

    venue_tags: List[VenueTagModel]
