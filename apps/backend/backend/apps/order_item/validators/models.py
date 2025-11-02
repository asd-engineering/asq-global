"""
backend.apps.order_item.validators.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt

from backend.apps.base.validators.annotated_validators import SanitizedStr
from backend.apps.order_item.types import OrderItemTypes


class OrderItemInputModel(BaseModel):
    """
    Order item input data validation model
    """

    order_item_id: Optional[PositiveInt] = None
    reference_id: Optional[PositiveInt] = None
    price: Optional[float] = None
    vat: Optional[int] = None
    order_item_type: OrderItemTypes
    order_item_name: Optional[SanitizedStr] = None
    order_item_description: Optional[SanitizedStr] = None
    quantity: int


class OrderItemPreliminaryCalculationInputModel(BaseModel):
    """
    Validation of the input details for the order items in the preliminary booking calculations
    """

    order_item_type: OrderItemTypes
    reference_id: PositiveInt
    quantity: Optional[int] = None
