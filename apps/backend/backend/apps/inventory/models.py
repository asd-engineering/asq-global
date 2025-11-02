"""
backend.apps.inventory.models
"""

from typing import List, Optional

from pydantic import BaseModel, Field, PositiveInt, ConfigDict

from backend.apps.system_service.types import (
    OrderItemTypes,
    SystemServiceTypes,
)


class SpaceServiceBalanceModel(BaseModel):
    """
    Space services balance output model
    """

    venue_service_id: PositiveInt
    system_service_id: PositiveInt
    max_inventory: int
    is_inventory_enabled: bool
    remaining_inventory: int = Field(ge=0)


class InventoryServiceModel(BaseModel):
    """
    Inventory service output model
    """

    model_config = ConfigDict(use_enum_values=True)

    system_service_id: PositiveInt
    system_service_name: str = Field(max_length=40)
    system_service_type: SystemServiceTypes
    venue_service_id: Optional[PositiveInt] = None
    price: Optional[float] = Field(ge=0.0)
    vat_rate: Optional[int] = Field(ge=0)
    description: Optional[str] = None
    max_inventory: Optional[int] = Field(None, ge=0)
    order_type: OrderItemTypes
    venue_service_order_type: Optional[OrderItemTypes] = None
    is_enabled: Optional[bool] = None
    is_inventory_enabled: Optional[bool] = None
    is_inventory_allowed: bool
    is_on_demand: Optional[bool] = None
    is_mandatory: bool
    space_ids: List[PositiveInt]
    is_venue: bool
    is_space: bool


class InventoryServiceUpdateInputModel(BaseModel):
    """
    Inventory service input model
    """

    price: Optional[float] = Field(None, ge=0.0)
    vat_rate: Optional[int] = None
    description: Optional[str] = Field(None, max_length=1024)
    is_enabled: Optional[bool] = None
    max_inventory: Optional[int] = Field(None, ge=0)
    is_on_demand: Optional[bool] = None
    is_inventory_enabled: Optional[bool] = None
    order_type: Optional[OrderItemTypes] = None
    is_mandatory: Optional[bool] = None
