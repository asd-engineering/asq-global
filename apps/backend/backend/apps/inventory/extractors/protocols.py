"""
backend.apps.inventory.extractors.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.inventory.models import InventoryServiceUpdateInputModel


@dataclass
class ExtractedInventoryServiceProtocol:
    """
    Step-component output type
    """

    inventory_service_fields: InventoryServiceUpdateInputModel
