"""
backend.apps.tag.extractors.protocols
"""

from typing import List

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass


@dataclass
class ExtractedTagIdsProtocol:
    """
    Step-component output type
    """

    tag_ids: List[PositiveInt]
