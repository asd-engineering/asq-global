"""
backend.apps.search.validators.models
"""

from typing import List, Optional

from pydantic import BaseModel, field_validator, Field
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.base.validators.annotated_validators import (
    ToLowerCaseStr,
    StrToDatetime,
)


class FiltersModel(BaseModel):
    """
    Filters pydantic validation model
    """

    price_from: Optional[float] = Field(None, validate_default=True)
    price_to: Optional[float] = Field(None, validate_default=True)
    slot_from: Optional[StrToDatetime] = None
    slot_to: Optional[StrToDatetime] = None
    categories: Optional[List[int]] = None
    facilities: Optional[List[int]] = None
    features: Optional[List[int]] = None
    is_direct_booking: Optional[bool] = None
    is_social: Optional[bool] = None
    is_post_payment: Optional[bool] = None
    attendees: Optional[int] = None
    configurations: Optional[List[int]] = None
    has_favorites_only: Optional[bool] = None
    collection_slug: Optional[str] = None
    has_distance_disabled: Optional[bool] = None
    tag: Optional[str] = None
    search: Optional[ToLowerCaseStr] = None

    @field_validator('price_from', 'price_to')
    def validate_price(
        cls, v: Optional[float], info: FieldValidationInfo  # noqa: B902
    ) -> Optional[float]:
        """
        Validate prices
        """

        if (
            v
            and info.field_name == 'price_from'
            and 'price_to' in info.data
            and v > info.data['price_to']
        ):
            raise ValueError(
                f'"{info.field_name}" value should be less or equal to "price_to" value'
            )

        if (
            v
            and info.field_name == 'price_to'
            and 'price_from' in info.data
            and v < info.data['price_from']
        ):
            raise ValueError(
                f'"{info.field_name}" value should be more or equal to "price_from" value'
            )

        return v


class SearchLocationModel(BaseModel):
    """
    Search location validation model
    """

    latitude: Optional[float] = None
    longitude: Optional[float] = None
