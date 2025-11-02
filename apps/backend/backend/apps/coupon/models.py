"""
backend.apps.coupon.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    Field,
    PositiveInt,
)

from backend.apps.base.validators.annotated_validators import DatetimeToUnix


class CouponModel(BaseModel):
    """
    Coupon pydantic validation model
    """

    coupon_id: PositiveInt
    venue_id: Optional[PositiveInt] = None
    space_id: Optional[PositiveInt] = None
    coupon_code: str = Field(..., max_length=50)
    coupon_description: Optional[str] = Field(None, max_length=500)
    starts_from: DatetimeToUnix
    expires_at: Optional[DatetimeToUnix] = None
    discount_percentage: int = Field(..., le=100)
    usage_limit: PositiveInt
    times_applied: int
    times_used: int
    is_active: bool
    is_multi_use: Optional[bool] = None
    ts_created: DatetimeToUnix
