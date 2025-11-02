"""
backend.apps.venue_service.validators.models
"""

from typing import Optional

from pydantic import Field, BaseModel, PositiveInt

from backend.apps.base.validators.annotated_validators import SanitizedStr
from backend.apps.system_service.types import OrderItemTypes


class VenueServiceInputModel(BaseModel):
    """
    Validation model for Venue Services creation
    """

    system_service_id: PositiveInt
    price: Optional[float] = Field(0.0, ge=0.0)
    vat_rate: Optional[int] = Field(0, ge=0)
    description: Optional[SanitizedStr] = Field(None, max_length=1024)
    is_inventory_enabled: bool
    is_on_demand: bool
    max_inventory: Optional[int] = Field(None, ge=0)
    order_type: Optional[OrderItemTypes] = None
    venue_service_order_type: Optional[OrderItemTypes] = None


class VenueServiceUpdateInputModel(BaseModel):
    """
    Validation model for Venue Services update
    """

    venue_service_id: PositiveInt
    price: Optional[float] = Field(None, ge=0.0)
    vat_rate: Optional[int] = Field(None, ge=0)
    description: Optional[SanitizedStr] = Field(None, max_length=1024)
    is_enabled: Optional[bool] = None
    max_inventory: Optional[int] = Field(None, ge=0)
    is_on_demand: Optional[bool] = None
    is_inventory_enabled: Optional[bool] = None
    order_type: Optional[OrderItemTypes] = None
    venue_service_order_type: Optional[OrderItemTypes] = None
