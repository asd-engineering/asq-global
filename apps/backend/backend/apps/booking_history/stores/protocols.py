"""
backend.apps.booking_history.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.booking_history.models import BookingHistoryModel


@dataclass(config=ArbitraryValidationConfig)
class BookingHistoryProtocol:
    """
    Step-component output data type
    """

    booking_history: List[BookingHistoryModel]
