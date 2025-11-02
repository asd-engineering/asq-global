"""
backend.apps.order_item.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.order_item.types import (
    OrderItemTypes,
    OrderItemStatuses,
)
from backend.apps.system_service.types import SystemServiceTypes


class OrderItemModel(BaseModel):
    """
    Order item validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    order_item_id: PositiveInt
    order_id: PositiveInt
    booking_id: PositiveInt
    reference_id: Optional[PositiveInt] = None
    order_item_type: OrderItemTypes
    space_name: Optional[str] = None
    configuration_name: Optional[str] = None
    max_guests: Optional[int] = None
    service_name: Optional[str] = None
    service_type: Optional[SystemServiceTypes] = None
    payment_id: Optional[str] = None
    is_mandatory: Optional[bool] = None
    order_item_price: float
    service_fee_rate: int
    service_fee: float
    vat_rate: int
    vat: float
    order_item_total: float
    discount_rate: Optional[int] = None
    discount_applied: bool = False
    discount: float
    quantity: Optional[PositiveInt] = None
    order_item_status: OrderItemStatuses
    order_item_name: Optional[str] = None
    order_item_description: Optional[str] = None


class OrderItemPreliminaryCalculationModel(BaseModel):
    """
    Validation for the order item preliminary calculation
    """

    reference_id: PositiveInt
    vat: float
    vat_total: float
    vat_rate: int
    service_fee: float
    order_item_price_service_fee_excluded: float
    order_item_price_with_service_fee_vat_excl: float
    order_item_total: float
    quantity: int
