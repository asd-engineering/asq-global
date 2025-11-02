"""
backend.apps.space_service.extractors.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.space_service.validators.models import (
    SpaceServicesCreateModel,
    SpaceServicesUpdateModel,
)


@dataclass
class ExtractedSpaceServicesToCreateProtocol:
    """
    Step-component output type
    """

    space_service_fields: List[SpaceServicesCreateModel]


@dataclass
class ExtractedSpaceServicesToUpdateProtocol:
    """
    Step-component output type
    """

    space_service_fields: List[SpaceServicesUpdateModel]
