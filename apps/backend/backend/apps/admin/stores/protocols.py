"""
backend.apps.admin.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.admin.models import BookingPayoutModel
from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class BookingPayoutsProtocol:
    """
    Step-component output data type
    """

    bookings: List[BookingPayoutModel]
