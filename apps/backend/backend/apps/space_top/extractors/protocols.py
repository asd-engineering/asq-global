"""
backend.apps.venue_tag.extractors.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.space_top.validators.models import SpaceTopUpdateModel


@dataclass
class ExtractedSpaceTopUpdateFieldsProtocol:
    """
    Step-component output type
    """

    update_fields: List[SpaceTopUpdateModel]
