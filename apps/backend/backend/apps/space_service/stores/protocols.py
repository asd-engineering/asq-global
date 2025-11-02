"""
backend.apps.space_service.stores.protocols
"""

from typing import List

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.space_service.models import (
    SpaceServiceModel,
    AvailableSpaceServiceModel,
)


@dataclass(config=ArbitraryValidationConfig)
class SpaceServicesProtocol:
    """
    Step-component output type
    """

    space_services: List[SpaceServiceModel]


@dataclass(config=ArbitraryValidationConfig)
class AvailableSpaceServicesProtocol:
    """
    Step-component output type
    """

    space_services: List[AvailableSpaceServiceModel]


@dataclass
class BulkDeletedSpaceServicesProtocol:
    """
    Step-component output type
    """

    are_deleted: bool
    deleted_ids: List[PositiveInt]
