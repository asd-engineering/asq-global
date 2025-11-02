"""
backend.apps.booking.validators.protocols
"""

from typing import List, Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.booking.models import (
    BookingModel,
)
from backend.apps.booking.validators.models import RefundInputModel
from backend.apps.order.models import OrderModel
from backend.apps.order_item.models import OrderItemModel


@dataclass(config=ArbitraryValidationConfig)
class CompletedCreatedSpaceBookingProtocol:
    """
    Step-component output data type
    """

    booking: BookingModel
    order: OrderModel
    order_items: List[OrderItemModel]


@dataclass(config=ArbitraryValidationConfig)
class CompletedCreatedVenueBookingProtocol:
    """
    Step-component output data type
    """

    booking: BookingModel
    order: OrderModel
    order_items: List[OrderItemModel]


@dataclass
class ValidBookingQueryParamsProtocol:
    """
    Step-component output data type
    """

    week: Optional[int]
    month: Optional[int]
    year: int


@dataclass
class ValidVenueWorkingTimeProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class ValidMandatoryServicesProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class ValidAttendeesProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class ValidBookingSlotsProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class ValidBookBeforeRulesProtocol:
    """
    Step-component output data type
    """

    is_allowed: bool


@dataclass
class ValidBookingLimitProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class ValidSpaceAvailabilityProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class AllowedCancellationProtocol:
    """
    Step-component output data type
    """

    is_cancellation_allowed: bool
    denial_reasons: List[str]


@dataclass
class AllowedBookingDecliningProtocol:
    """
    Step-component output data type
    """

    is_declining_allowed: bool
    denial_reasons: List[str]


@dataclass
class AllowedDisputeOpeningProtocol:
    """
    Step-component output data type
    """

    is_dispute_allowed: bool
    denial_reasons: List[str]


@dataclass
class AllowedRefundingProtocol:
    """
    Step-component output data type
    """

    is_refunding_allowed: bool
    denial_reasons: List[str]


@dataclass(config=ArbitraryValidationConfig)
class RefundPreparationProtocol:
    """
    Step-component output data type
    """

    is_refunding_allowed: bool
    payment_id: Optional[str]
    refund_body: Optional[RefundInputModel]
    is_change_request: Optional[bool] = False


@dataclass
class RefundBookingProtocol:
    """
    Step-component output data type
    """

    is_refund_finished: bool
    refund_id: Optional[str]
    refunded_total: float


@dataclass
class ValidInventoryLimitsProtocol:
    """
    Step-component output data type
    """

    is_valid: bool


@dataclass
class ValidSpaceActivityProtocol:
    """
    Step-component output data type
    """

    is_allowed: bool


@dataclass
class AllowedFreeBookingProtocol:
    """
    Step-component output data type
    """

    is_allowed: bool
