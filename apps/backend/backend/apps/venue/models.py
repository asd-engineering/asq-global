"""
backend.apps.venue.models
"""

from typing import Optional, List

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    PositiveInt,
    field_validator,
    ConfigDict,
)
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.venue.types import VenueType


class WorkingTimeModel(BaseModel):
    """
    E.g.: {
        'week_day': 1,  # day of the week number (from 1 to 7)
        'open_time': 540,  # in minutes starting from the midnight
        'close_time': 1260,  # in minutes starting from the midnight
    }
    Closing time in minutes must be greater than opening time.
    """

    week_day: int = Field(ge=1, le=7)
    open_time: int = Field(ge=0, le=1440)
    close_time: int = Field(ge=0, le=1440)

    @field_validator('close_time')
    def validate_closing_time(
        cls, v: int, info: FieldValidationInfo  # noqa: B902
    ) -> int:
        """
        Validate venue closing time value. Must be greater than opening time.
        """

        if 'open_time' in info.data and v > info.data['open_time']:
            return v
        raise ValueError(
            'Venue closing time must be greater than opening time'
        )


class VenueModel(BaseModel):
    """
    Venue pydantic validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    venue_id: PositiveInt
    venue_name: str
    venue_description: Optional[str] = None
    venue_rules: Optional[str] = None
    geo_id: PositiveInt
    working_time: List[WorkingTimeModel]
    address: Optional[str] = None
    place_id: Optional[str] = None
    organisation_id: PositiveInt
    organisation_name: Optional[str] = None
    allow_customer_catering: bool
    contact_name: str
    contact_phone: Optional[str] = None
    contact_email: EmailStr
    is_active: bool
    is_deleted: Optional[bool] = False
    venue_type: VenueType
    venue_slug: str
    venue_url: str
    venue_images: List[str]
    host_avatar_link: Optional[str] = None
    min_price: Optional[float] = None
    spaces_count: Optional[int] = None
    venue_meta_title: Optional[str] = None
    venue_meta_description: Optional[str] = None

    def __post_init__(self):
        """
        Round min price to 2 decimals.
        """

        self.min_price = round(self.min_price, 2)
