"""
backend.apps.space.extractors.protocols
"""

from typing import List, Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.space.validators.models import (
    SpaceInputModel,
    SpaceUpdateInputModel,
    SpacesAvailabilityInputModel,
    SpaceSeoInputModel,
)


@dataclass
class ExtractedSpaceIdProtocol:
    """
    Step-component output type
    """

    space_id: Optional[PositiveInt]


@dataclass
class ExtractedSpaceIdsProtocol:
    """
    Step-component output type
    """

    space_ids: List[PositiveInt]


@dataclass
class ExtractedSpaceSlugsProtocol:
    """
    Step-component output type
    """

    space_slugs: List[str]


@dataclass
class ExtractedSpaceFieldsProtocol:
    """
    Step-component output type
    """

    space_fields: SpaceInputModel


@dataclass
class ExtractedSpaceUpdateFieldsProtocol:
    """
    Step-component output type
    """

    space_fields: SpaceUpdateInputModel


@dataclass
class ExtractedSpacesAvailabilityFieldsProtocol:
    """
    Step-component output data type
    """

    availability_fields: SpacesAvailabilityInputModel


@dataclass
class ExtractedVenueSpacesRequestProtocol:
    """
    Step-component output type
    """

    venue_id: PositiveInt
    show_all_spaces: Optional[bool] = False


@dataclass
class ExtractedSpaceSeoProtocol:
    """
    Step-component output type
    """

    seo: SpaceSeoInputModel
