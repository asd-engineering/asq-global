"""
backend.apps.space_service.validators.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.space_service.models import SpaceServiceModel


@dataclass(config=ArbitraryValidationConfig)
class CompletedBulkUpdatedSpaceServicesProtocol:
    """
    Step-component output data type
    """

    space_service_records: List[SpaceServiceModel]
    are_deleted: bool
    are_updated: bool
