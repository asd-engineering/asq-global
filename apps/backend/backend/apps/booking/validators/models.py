"""
backend.apps.booking.validators.models
"""

from typing import Optional, Any, Dict, List

from pydantic import (
    BaseModel,
    PositiveInt,
    field_validator,
    EmailStr,
    ConfigDict,
)
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    ToLowerCaseStr,
    ToValidPhone,
    StrToDatetime,
    str_to_datetime,
)
from backend.apps.order.validators.models import OrderMetaModel
from backend.apps.order_item.types import OrderItemTypes
from backend.apps.order_item.validators.models import (
    OrderItemPreliminaryCalculationInputModel,
)


class BookingUpdateModel(BaseModel):
    """
    Booking update fields validation model
    """

    model_config = ConfigDict(extra='forbid')

    extend_reservation: bool = False
    is_visible: bool = True
    dispute_text: Optional[SanitizedStr] = None


class BookingMeetingModel(BaseModel):
    """
    Booking meeting fields update validation model
    """

    model_config = ConfigDict(extra='forbid')

    meeting_name: SanitizedStr
    meeting_description: Optional[SanitizedStr] = None
    order_meta: Optional[OrderMetaModel] = None
    is_afterpay_requested: bool = False


class BookingCustomerModel(BaseModel):
    """
    Booking customer fields validation model
    """

    email: ToLowerCaseStr[EmailStr]
    full_name: Optional[SanitizedStr] = None
    phone: Optional[ToValidPhone] = None
    comment: Optional[SanitizedStr] = None


class BookingInputModel(BaseModel):
    """
    Model for request body validation during the booking creation process
    """

    # venue_id: Optional[PositiveInt] = None  # TODO: Not needed until offers feature is implemented
    space_id: Optional[PositiveInt] = None
    booking_start: StrToDatetime
    booking_end: StrToDatetime
    attendees: PositiveInt
    # preparation_time: Optional[PositiveInt] = None  # TODO: Not needed until offers feature is implemented
    # cleaning_time: Optional[PositiveInt] = None  # TODO: Not needed until offers feature is implemented
    # is_offer: bool = False  # TODO: Not needed until offers feature is implemented
    force_cancel: bool = False
    booking_id_to_cancel: Optional[PositiveInt] = None
    # order_cancellation_time: Optional[PositiveInt] = None  # TODO: Not needed until offers feature is implemented
    # offer_validity_time: Optional[PositiveInt] = None  # TODO: Not needed until offers feature is implemented
    is_reservation_extended: bool = False
    is_pending_for_discount: bool = False
    # customer: Optional[BookingCustomerModel] = None  # TODO: Not needed until offers feature is implemented

    @field_validator('booking_start')
    def validate_slots(
        cls, v: str, info: FieldValidationInfo  # noqa: B902
    ) -> str:
        """
        Validate string fields
        """

        if (
            v
            and 'booking_end' in info.data
            and str_to_datetime(v) >= str_to_datetime(info.data['booking_end'])
        ):
            raise ValueError(
                'Booking start datetime must be less then booking end'
            )

        return v


class AmountModel(BaseModel):
    """
    Refund amount validation model
    """

    currency: str
    value: str


class RefundInputModel(BaseModel):
    """
    Refund Input validation model
    """

    amount: AmountModel
    metadata: Dict[str, Any]


class PreliminaryBookingCalculationsInputModel(BaseModel):
    """
    Validation of the preliminary booking calculation details input
    """

    booking_start: StrToDatetime
    booking_end: StrToDatetime
    is_discount_requested: bool
    order_items: List[OrderItemPreliminaryCalculationInputModel]

    @field_validator('order_items')
    def validate_order_items(cls, v):  # noqa: B902
        """
        Check that order items have at least 2 mandatory items: SPACE and CONFIGURATION
        """

        if not v:
            raise ValueError('Order items list must not be empty')

        if len(v) < 2:
            raise ValueError(
                'At least 2 mandatory order items must be provided'
            )

        has_space_item = False
        has_configuration_item = False
        for item in v:
            if item.order_item_type == OrderItemTypes.SPACE:
                has_space_item = True
            elif item.order_item_type == OrderItemTypes.CONFIGURATION:
                has_configuration_item = True

        if not has_space_item or not has_configuration_item:
            raise ValueError(
                'Missing one of the required order items (SPACE or CONFIGURATION)'
            )

        return v


class BookingEditModeModel(BaseModel):
    """
    Booking edit mode validation model
    """

    booking_id: PositiveInt
