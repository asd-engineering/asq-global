"""
backend.apps.payment.mappings.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.booking.types import BookingStatusTypes
from backend.apps.order.types import OrderStateTypes, OrderStatusTypes
from backend.apps.order_item.types import OrderItemStatuses


@dataclass
class PaymentToOrderStatusProtocol:
    """
    Step-component output data type
    """

    payment_status: str
    order_status: Optional[OrderStatusTypes]
    order_state: Optional[OrderStateTypes]


@dataclass
class PaymentToOrderItemStatusProtocol:
    """
    Step-component output data type
    """

    payment_status: str
    order_item_status: Optional[OrderItemStatuses]


@dataclass
class PaymentToBookingStatusProtocol:
    """
    Step-component output data type
    """

    payment_status: str
    booking_status: Optional[BookingStatusTypes]
