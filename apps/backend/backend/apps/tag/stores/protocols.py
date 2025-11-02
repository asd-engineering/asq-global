"""
backend.apps.tag.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.tag.models import TagModel


@dataclass(config=ArbitraryValidationConfig)
class TagsProtocol:
    """
    Typify the output data of the step-component
    """

    tags: List[TagModel]
