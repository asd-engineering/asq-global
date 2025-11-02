"""
backend.apps.booking_history.models
"""

from pydantic import (
    BaseModel,
    ConfigDict,
)

from backend.apps.base.validators.annotated_validators import DatetimeToUnix
from backend.apps.booking.types import (
    BookingStatusTypes,
)
from backend.apps.order.types import OrderStatusTypes, OrderStateTypes


class BookingHistoryModel(BaseModel):
    """
    Booking history validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    booking_status: BookingStatusTypes
    order_status: OrderStatusTypes
    order_state: OrderStateTypes
    ts_created: DatetimeToUnix
