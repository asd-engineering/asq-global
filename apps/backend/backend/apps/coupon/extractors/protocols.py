"""
backend.apps.coupon.extractors.protocols
"""

from typing import Optional

from pydantic import Field, PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.base.validators.annotated_validators import SanitizedStr
from backend.apps.coupon.validators.models import (
    CouponCreationInputModel,
    CouponEditingInputModel,
)


@dataclass
class ExtractedCouponCodeProtocol:
    """
    Step-component output type
    """

    coupon_code: SanitizedStr = Field(max_length=50)


@dataclass
class ExtractedCouponIdProtocol:
    """
    Step-component output type
    """

    coupon_id: Optional[PositiveInt]


@dataclass
class ExtractedCouponCreationFieldsProtocol:
    """
    Step-component output type
    """

    coupon_fields: CouponCreationInputModel


@dataclass
class ExtractedCouponEditFieldsProtocol:
    """
    Step-component output type
    """

    coupon_fields: CouponEditingInputModel
