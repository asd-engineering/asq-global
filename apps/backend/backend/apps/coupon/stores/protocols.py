"""
backend.apps.coupon.stores.protocols
"""

from typing import Optional, List

from pydantic.dataclasses import dataclass

from backend.apps.coupon.models import CouponModel


@dataclass
class CouponProtocol:
    """
    Step-component output data type
    """

    coupon: Optional[CouponModel]


@dataclass
class CouponsProtocol:
    """
    Step-component output data type
    """

    coupons: List[CouponModel]
