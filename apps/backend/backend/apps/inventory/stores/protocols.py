"""
backend.apps.inventory.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.inventory.models import InventoryServiceModel
from backend.apps.inventory.models import SpaceServiceBalanceModel


@dataclass
class SpaceServiceBalanceProtocol:
    """
    Step-component output data type
    """

    space_service_balance_records: List[SpaceServiceBalanceModel]


@dataclass
class InventoryServicesProtocol:
    """
    Step-component output type
    """

    inventory_service_records: List[InventoryServiceModel]
