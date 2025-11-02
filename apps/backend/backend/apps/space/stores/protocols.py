"""
backend.apps.space.stores.protocols
"""

from typing import List, Optional

from pydantic import PositiveInt, Field
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.space.models import (
    SpaceModel,
    SpaceAvailability,
    SpaceSeoModel,
    SpaceSEOExtraModel,
    SpaceFAQModel,
)
from backend.apps.venue.models import WorkingTimeModel


@dataclass
class SpaceProtocol:
    """
    Step-component output data type
    """

    space: Optional[SpaceModel]


@dataclass
class SpacesProtocol:
    """
    Step-component output data type
    """

    spaces: List[SpaceModel]


@dataclass(config=ArbitraryValidationConfig)
class CollectionSpacesProtocol:
    """
    Step-component output type
    """

    result: List[SpaceModel]
    page: Optional[int]
    size: Optional[int]
    total_pages: int


@dataclass
class SpaceWorkingTimeProtocol:
    """
    Step-component output data type
    """

    working_time_records: List[WorkingTimeModel] = Field(min_items=1)


@dataclass
class FavoredSpaceProtocol:
    """
    Step-component output data type
    """

    account_id: PositiveInt
    space_id: PositiveInt


@dataclass
class SpacesAvailabilityProtocol:
    """
    Step-component output data type
    """

    spaces_availability: List[SpaceAvailability]


@dataclass(config=ArbitraryValidationConfig)
class SpaceSeoProtocol:
    """
    Step-component output type
    """

    seo: SpaceSeoModel


@dataclass(config=ArbitraryValidationConfig)
class SpaceSeoExtraProtocol:
    """
    Step-component output type
    """

    seo_extra: List[SpaceSEOExtraModel]


@dataclass(config=ArbitraryValidationConfig)
class SpaceFaqsProtocol:
    """
    Step-component output type
    """

    faqs: List[SpaceFAQModel]
