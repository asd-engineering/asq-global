"""
backend.apps.coupon.validators.models
"""

from typing import Optional

from pydantic import Field, BaseModel, field_validator

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    StrToDatetime,
)


class BaseCouponInputModel(BaseModel):
    """
    Coupon fields pydantic input base validation model
    """

    coupon_code: SanitizedStr = Field(max_length=50)
    coupon_description: Optional[SanitizedStr] = Field(None, max_length=500)
    starts_from: StrToDatetime
    expires_at: Optional[StrToDatetime] = None
    discount_percentage: int = Field(..., ge=1, le=100)
    usage_limit: Optional[int] = Field(
        None, ge=1, le=999, validate_default=True
    )
    is_active: bool
    is_multi_use: bool

    @field_validator('usage_limit')
    def set_default_usage_limit(cls, v: Optional[int]) -> int:  # noqa: B902
        """
        Set default usage limit
        """

        return v if v else 1


class CouponCreationInputModel(BaseCouponInputModel):
    """
    Coupon fields pydantic input validation model for coupon creation
    """


class CouponEditingInputModel(BaseCouponInputModel):
    """
    Coupon fields pydantic input validation model for coupon editing
    """

    coupon_code: Optional[SanitizedStr] = Field(None, max_length=50)
    starts_from: Optional[StrToDatetime] = None
    discount_percentage: Optional[int] = Field(None, ge=1, le=100)
    is_active: Optional[bool] = None
    is_multi_use: Optional[bool] = None
