"""
backend.apps.calendar.extractors.protocols
"""

from datetime import datetime
from typing import Optional, List

from pydantic import field_validator
from pydantic.dataclasses import dataclass

from backend.apps.calendar.validators.models import (
    CalendarRequestFields,
    CalendarNotificationDetailsModel,
)


@dataclass
class ExtractedCalendarRequestFieldsProtocol:
    """
    Step-component output type
    """

    calendar_request_fields: CalendarRequestFields


@dataclass
class ExtractedNotificationDetailsProtocol:
    """
    Step-component output type
    """

    notification_details: CalendarNotificationDetailsModel


@dataclass
class ExtractedCalendarDataProtocol:
    """
    Step-component output type
    """

    week: Optional[int]
    months: Optional[List[int]]
    year: Optional[int]

    @field_validator('year')
    def set_year(cls, v: Optional[int]) -> Optional[int]:  # noqa: B902
        """
        Set year value if missing
        """

        if not v:
            return datetime.now().year
        return v

    @field_validator('week')
    def validate_week(cls, v: Optional[int]) -> Optional[int]:  # noqa: B902
        """
        Validate week value, must be in range from 1 to 53.
        """

        if v and v not in range(1, 54):
            raise ValueError('Week value must be in range from 1 to 53')
        return v

    @field_validator('months')
    def validate_and_set_months(
        cls, v: Optional[List[int]]  # noqa: B902
    ) -> Optional[List[int]]:
        """
        Validate and set month values. Must be in range from 1 to 12.
        """

        if not v:
            return v

        for month in v:
            month = month or datetime.now().month
            if month not in range(1, 13):
                raise ValueError('Month value must be in range from 1 to 12')
        return v
