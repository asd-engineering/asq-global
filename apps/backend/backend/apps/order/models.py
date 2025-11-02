"""
backend.apps.order.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    PositiveInt,
    ConfigDict,
)

from backend.apps.base.validators.annotated_validators import (
    DatetimeToUnix,
    DatetimeToStr,
)
from backend.apps.order.types import (
    OrderStatusTypes,
    OrderStateTypes,
)
from backend.apps.order.validators.models import OrderMetaModel


class OrderBookingModel(BaseModel):
    """
    Pydantic validation model for the order booking object
    """

    booking_id: PositiveInt
    venue_name: str
    space_name: str
    booking_start: DatetimeToStr
    booking_end: DatetimeToStr
    payment_invoice_id: Optional[str] = None
    attendees: Optional[int] = None


class OrderModel(BaseModel):
    """
    Pydantic validation model for Order.
    """

    model_config = ConfigDict(use_enum_values=True)

    order_id: PositiveInt
    booking_id: Optional[PositiveInt] = None
    booking: Optional[OrderBookingModel] = None
    order_status: OrderStatusTypes
    order_subtotal: float = 0.0
    service_fee: float = 0.0
    service_fee_vat: float = 0.0
    service_fee_total: float = 0.0
    vat_total: float = 0.0
    order_total_vat_excl: float = 0.0
    order_total: float = 0.0
    payout_total: Optional[float] = None
    total_paid: float = 0.0
    refunded_total: float = 0.0
    discount_total: float = 0.0
    order_state: OrderStateTypes
    ts_host_approval_dl: Optional[DatetimeToUnix] = None
    ts_customer_approval_dl: Optional[DatetimeToUnix] = None
    ts_order_cancellation_dl: DatetimeToUnix
    order_dispute_th: int
    ts_order_dispute_dl: Optional[DatetimeToUnix] = None
    ts_offer_validity_dl: Optional[DatetimeToUnix] = None
    ts_payment_expiration_dl: Optional[DatetimeToUnix] = None
    payment_link: Optional[str] = None
    order_meta: Optional[OrderMetaModel] = None
    ts_created: Optional[DatetimeToStr] = None
