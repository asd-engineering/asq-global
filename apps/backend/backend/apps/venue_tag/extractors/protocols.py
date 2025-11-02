"""
backend.apps.venue_tag.extractors.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.validators.annotated_validators import SanitizedStr
from backend.apps.venue_tag.validators.models import TagFieldsModel


@dataclass
class ExtractedVenueTagProtocol:
    """
    Step-component output type
    """

    venue_tag: Optional[SanitizedStr]


@dataclass
class ExtractedTagFieldsProtocol:
    """
    Step-component output type
    """

    tag_fields: TagFieldsModel
