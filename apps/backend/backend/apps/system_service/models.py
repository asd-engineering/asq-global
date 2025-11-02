"""
backend.apps.system_service.models
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict

from backend.apps.system_service.types import (
    OrderItemTypes,
    SystemServiceTypes,
)


class BaseSystemServiceModel(BaseModel):
    """
    Base system service validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    system_service_id: int
    system_service_name: str
    description: Optional[str] = None
    system_service_type: SystemServiceTypes
    is_vendor_manageable: bool
    allow_on_demand: bool
    is_always_on_demand: bool
    is_inventory_allowed: bool
    expect_quantity: bool
    order_type: OrderItemTypes
    venue_service_order_type: OrderItemTypes
    is_space: bool
    is_venue: bool
