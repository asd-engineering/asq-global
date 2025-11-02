"""
backend.apps.space.validators.models
"""

from typing import Optional, List

from pydantic import field_validator, PositiveInt, Field, BaseModel, ConfigDict

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    StrToDatetime,
)
from backend.apps.space.types import SpaceBookingTypes
from backend.apps.space_category.validators.models import (
    SpaceCategoryInputModel,
)


class BaseSpaceInputModel(BaseModel):
    """
    Space fields pydantic input base validation model
    """

    model_config = ConfigDict(
        use_enum_values=True, arbitrary_types_allowed=True
    )

    internal_name: SanitizedStr = Field(max_length=100)
    space_description: Optional[str] = Field(None, max_length=1000)
    access_instructions: Optional[str] = None
    booking_limit: int = Field(ge=0)
    categories: Optional[List[SpaceCategoryInputModel]] = None
    space_size: PositiveInt
    has_discount: bool
    discount_percentage: Optional[PositiveInt] = None
    discount_description: Optional[str] = None
    wifi_name: SanitizedStr = Field(max_length=40)
    wifi_code: Optional[SanitizedStr] = Field(None, max_length=40)
    space_booking_type: SpaceBookingTypes
    cancellation_th: Optional[int] = Field(
        24, gt=0
    )  # default cancellation time is 24h
    book_before_min_th: int = Field(24, ge=0)  # default value is 24h
    host_approval_th: Optional[PositiveInt] = None
    half_day_price: float = Field(ge=0)
    short_day_price: float = Field(ge=0)
    day_price: float = Field(ge=0)
    full_day_price: float = Field(ge=0)
    service_break: Optional[int] = 0
    preparation_time: Optional[PositiveInt] = 0
    is_afterpay_allowed: bool = False
    is_payment_options_selectable: bool = True

    @field_validator('service_break')
    def validate_service_break(
        cls, v: Optional[int]  # noqa: B902
    ) -> Optional[int]:
        """
        Validate service break value. Must be one of 0, 30, 60, 90, 120.
        """

        if v is not None and v in (0, 30, 60, 90, 120):
            return v
        raise ValueError('Value must be one of 0, 30, 60, 90 or 120')


class SpaceInputModel(BaseSpaceInputModel):
    """
    Space fields pydantic input validation model for space creation
    """

    venue_id: PositiveInt
    label_id: PositiveInt


class SpaceUpdateInputModel(BaseSpaceInputModel):
    """
    Space fields pydantic input validation model for space update
    """

    space_size: Optional[PositiveInt] = None
    has_discount: Optional[bool] = None
    booking_limit: Optional[int] = Field(None, ge=0)
    internal_name: Optional[SanitizedStr] = Field(None, max_length=100)
    wifi_name: Optional[SanitizedStr] = Field(None, max_length=40)
    space_booking_type: Optional[SpaceBookingTypes] = None
    cancellation_th: Optional[int] = Field(None, gt=0)
    book_before_min_th: Optional[int] = Field(None, ge=0)
    half_day_price: Optional[float] = Field(None, ge=0)
    short_day_price: Optional[float] = Field(None, ge=0)
    day_price: Optional[float] = Field(None, ge=0)
    full_day_price: Optional[float] = Field(None, ge=0)
    service_break: Optional[int] = None
    preparation_time: Optional[PositiveInt] = None
    is_active: Optional[bool] = None
    is_afterpay_allowed: Optional[bool] = None
    is_payment_options_selectable: Optional[bool] = None


class SpacesAvailabilityInputModel(BaseModel):
    """
    Venue availability input data validation
    """

    spaces_ids: List[PositiveInt]
    slot_from: StrToDatetime
    slot_to: StrToDatetime
    is_month: bool = True
    reason: Optional[SanitizedStr] = None
    is_opened: bool


class SpaceSeoInputModel(BaseModel):
    """
    Validation model for space SEO details update flow
    """

    space_id: PositiveInt
    h1: Optional[str] = None
    h2: Optional[str] = None
    description: Optional[str] = None
