"""
backend.apps.booking.models
"""

from typing import Optional, List

from pydantic import (
    BaseModel,
    PositiveInt,
    ConfigDict,
)

from backend.apps.base.validators.annotated_validators import DatetimeToUnix
from backend.apps.booking.types import (
    BookingStatusTypes,
    BookingTypes,
)
from backend.apps.coupon.models import CouponModel
from backend.apps.order_item.models import OrderItemPreliminaryCalculationModel
from backend.apps.venue.models import WorkingTimeModel
from backend.main import settings


class BookingMetaModel(BaseModel):
    """
    Booking meta validation model
    """

    coupon: Optional[CouponModel] = None
    venue_working_time: List[WorkingTimeModel] = None
    is_prospect_booking: bool = False
    is_opted_out: bool = False


class BookingModel(BaseModel):
    """
    Booking validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    booking_id: PositiveInt
    venue_id: Optional[PositiveInt] = None
    venue_name: Optional[str] = None
    space_id: Optional[PositiveInt] = None
    space_name: Optional[str] = None
    week_number: Optional[PositiveInt] = None
    day_number: Optional[PositiveInt] = None
    booking_date_as_string: Optional[str] = None
    booking_start_as_string: Optional[str] = None
    booking_end_as_string: Optional[str] = None
    slot_start: DatetimeToUnix
    slot_end: DatetimeToUnix
    start_time: Optional[str] = None  # '10:00'
    end_time: Optional[str] = None  # '12:00'
    tech_slot_start: Optional[DatetimeToUnix] = None
    tech_slot_end: Optional[DatetimeToUnix] = None
    attendees: PositiveInt
    reservation_time: PositiveInt
    order_cancellation_time: Optional[PositiveInt] = None
    ts_reservation_end: DatetimeToUnix
    is_reservation_extended: bool
    is_on_dispute: bool = False
    is_discount_applied: bool = False
    is_afterpay_requested: bool
    offer_validity_time: Optional[PositiveInt] = None
    meeting_name: Optional[str] = None
    meeting_description: Optional[str] = None
    booking_status: BookingStatusTypes
    booking_type: BookingTypes
    cancellation_reason: Optional[str] = None
    is_visible: bool
    is_deleted: Optional[bool] = None
    is_on_change_mode: Optional[bool] = None
    booking_hash: Optional[str] = None
    booking_meta: Optional[BookingMetaModel] = None
    origin_id: Optional[PositiveInt] = None
    can_be_edited: Optional[bool] = None
    ts_created: Optional[DatetimeToUnix] = None


class BookingCalculationModel(BaseModel):
    """
    Validation model for the booking calculations
    """

    space_price: float
    space_price_service_fee_excluded: float
    space_price_with_discount_service_fee: float
    space_price_with_service_fee_vat_excl: float
    space_price_with_discount: float
    space_price_discount: float
    space_price_vat: float
    space_vat_total: float
    configuration_price: float
    configuration_price_service_fee_excluded: float
    configuration_price_with_discount_service_fee: float
    configuration_price_with_service_fee_vat_excl: float
    configuration_price_with_discount: float
    configuration_price_discount: float
    configuration_price_vat: float
    configuration_vat_total: float
    order_items: List[OrderItemPreliminaryCalculationModel]
    service_fee_total: float
    service_fee_vat: float
    service_fee_total_vat_incl: float
    service_fee_rate: int
    total_vat_excl: float
    vat_21: float
    vat_9: float
    vat_rate: int
    subtotal: float
    total_vat: float
    total_vat_incl: float
    discount: float
    discount_rate: int
    payout_total: Optional[float] = 0.0
    is_reservations_limit_reached: Optional[bool] = False
    reservations_limit: Optional[int] = settings.RESERVATIONS_LIMIT
