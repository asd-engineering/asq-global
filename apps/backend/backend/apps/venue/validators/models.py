"""
backend.apps.venue.validators.models
"""

from typing import List, Optional

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    PositiveInt,
    ConfigDict,
)

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    ToValidPhone,
)
from backend.apps.venue.models import WorkingTimeModel
from backend.apps.venue.types import VenueType


class VenueInputModel(BaseModel):
    """
    Model for validating venue input data
    """

    model_config = ConfigDict(use_enum_values=True)

    venue_name: SanitizedStr = Field(min_length=3, max_length=100)
    venue_description: str = Field(max_length=3000, min_length=3)
    venue_rules: Optional[str] = Field(None, max_length=3000)
    place_id: str
    working_time: List[WorkingTimeModel]
    allow_customer_catering: Optional[bool] = None
    contact_name: SanitizedStr = Field(min_length=3, max_length=40)
    contact_phone: Optional[ToValidPhone] = None
    contact_email: EmailStr
    is_active: Optional[bool] = None
    label_id: Optional[PositiveInt] = None
    venue_type: Optional[VenueType] = VenueType.BUSINESS


class VenueUpdateInputModel(BaseModel):
    """
    Model for validating venue input data
    """

    model_config = ConfigDict(use_enum_values=True)

    venue_name: Optional[SanitizedStr] = Field(
        None, min_length=3, max_length=100
    )
    venue_description: Optional[str] = Field(None, max_length=3000)
    venue_rules: Optional[str] = Field(
        None, max_length=3000, validate_default=True
    )
    place_id: Optional[str] = None
    working_time: Optional[List[WorkingTimeModel]] = None
    allow_customer_catering: Optional[bool] = None
    contact_name: Optional[SanitizedStr] = Field(
        None, min_length=3, max_length=50
    )
    contact_phone: Optional[ToValidPhone] = None
    contact_email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    label_id: Optional[int] = None
    venue_type: Optional[VenueType] = None
