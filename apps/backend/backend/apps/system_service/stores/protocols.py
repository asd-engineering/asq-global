"""
backend.apps.system_service.stores.protocols
"""

from typing import List

from pydantic import Field
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.system_service.models import BaseSystemServiceModel


@dataclass(config=ArbitraryValidationConfig)
class SystemServicesProtocol:
    """
    Step-component output type
    """

    system_services: List[BaseSystemServiceModel] = Field(min_items=1)
