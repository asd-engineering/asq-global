"""
backend.apps.space.models
"""

import datetime
from typing import Optional, List, Union

from pydantic import (
    BaseModel,
    PositiveInt,
    ConfigDict,
)

from backend.apps.account.types import LocaleType
from backend.apps.base.validators.annotated_validators import DatetimeToUnix
from backend.apps.image.models import ImageModel
from backend.apps.space.types import SpaceBookingTypes
from backend.apps.space_category.models import SpaceCategoryModel


class AvailabilityModel(BaseModel):
    """
    Custom space availability management.
    Shows the datetime when the space is additionally opened or closed.
    Has more priority than venue working time.
    """

    slot_from: DatetimeToUnix
    slot_to: DatetimeToUnix
    is_opened: bool


class SpaceModel(BaseModel):
    """
    Space pydantic validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    space_id: int
    venue_id: int
    venue_name: Optional[str] = None
    organisation_name: Optional[str] = None
    space_name: str
    internal_name: str
    address: Optional[str] = None
    space_description: Optional[str] = None
    space_reference: str
    access_instructions: Optional[str] = None
    booking_limit: int
    space_size: int
    has_discount: bool
    discount_percentage: Optional[int] = None
    discount_description: Optional[str] = None
    wifi_name: str
    wifi_code: Optional[str] = None
    space_booking_type: SpaceBookingTypes
    cancellation_th: Optional[int] = None
    book_before_min_th: int
    book_before_max_th: int
    host_approval_th: Optional[int] = None
    short_day_price: float
    half_day_price: float
    day_price: float
    full_day_price: float
    preparation_time: Optional[int] = None
    service_break: int
    space_url: str
    is_active: bool
    min_guests: Optional[int] = None
    max_guests: Optional[int] = None
    space_categories: Optional[List[SpaceCategoryModel]] = None
    space_images: Optional[List[ImageModel]] = None
    space_availability: Optional[List[AvailabilityModel]] = None
    is_favorite: Optional[bool] = False
    vat_rate: Optional[int] = None
    service_fee_rate: Optional[int] = None
    host_avatar_link: Optional[str] = None
    is_current_user_owner: Optional[bool] = False
    is_afterpay_allowed: Optional[bool] = False
    is_payment_options_selectable: Optional[bool] = True
    is_highlighted: Optional[bool] = False
    is_prospect: Optional[bool] = False
    is_new: Optional[bool] = False
    is_deleted: Optional[bool] = False


class SpaceAvailability(BaseModel):
    """
    SpaceAvailability pydantic validation model
    """

    space_availability_id: Optional[PositiveInt] = None
    space_id: PositiveInt
    slot_from: Union[DatetimeToUnix, int]
    slot_to: Union[DatetimeToUnix, int]
    is_opened: bool
    calendar_event_uid: Optional[str] = None
    calendar_id: Optional[str] = None
    slot_name: Optional[str] = None
    slot_description: Optional[str] = None


class PreparedSlotsModel(BaseModel):
    """
    PrepareSlotsModel pydantic validation model
    """

    space_id: PositiveInt
    is_opened: bool
    slot_from: datetime.datetime
    slot_to: datetime.datetime


class SpaceSeoModel(BaseModel):
    """
    The space seo validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    space_id: PositiveInt
    h1: str
    h2: Optional[str] = None
    description: Optional[str] = None
    meta_title: str
    meta_description: str
    language: LocaleType


class SpaceSEOExtraModel(BaseModel):
    """
    The space extra SEO text validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    space_id: PositiveInt
    title: str
    description: str
    language: LocaleType


class SpaceFAQModel(BaseModel):
    """
    The space FAQs validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    space_id: PositiveInt
    question: str
    answer: str
    language: LocaleType
