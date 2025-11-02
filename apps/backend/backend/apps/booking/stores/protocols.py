"""
backend.apps.booking.stores.protocols
"""

from typing import List, Optional

from pydantic import Field, PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.booking.models import (
    BookingModel,
    BookingCalculationModel,
)
from backend.apps.booking.types import BookingTypes


@dataclass(config=ArbitraryValidationConfig)
class BookingProtocol:
    """
    Step-component output data type
    """

    booking: Optional[BookingModel]


@dataclass(config=ArbitraryValidationConfig)
class OriginalBookingProtocol:
    """
    Step-component output data type
    """

    booking: Optional[BookingModel]


@dataclass(config=ArbitraryValidationConfig)
class BookingsProtocol:
    """
    Step-component output data type
    """

    bookings: List[BookingModel]


@dataclass
class BookingRenewalTimeProtocol:
    """
    Step-component output data type
    """

    is_reservation_extended: bool
    renewal_time: int = Field(..., ge=0)


@dataclass
class BookingIdProtocol:
    """
    Step-component output data type
    """

    booking_id: PositiveInt


@dataclass
class BookingCalculationProtocol:
    """
    Step-component output data type
    """

    booking_calculation: BookingCalculationModel


@dataclass
class BookingTypeProtocol:
    """
    Step-component output data type
    """

    booking_type: BookingTypes
