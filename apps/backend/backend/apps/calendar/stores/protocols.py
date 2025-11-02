"""
backend.apps.calendar.stores.protocols
"""

from typing import List, Optional

from pycronofy import Client
from pydantic.dataclasses import dataclass
from pydantic.fields import Field

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.calendar.models import (
    CalendarModel,
    CalendarEventModel,
    MultipleCalendarClientsModel,
    CalendarDataModel,
)
from backend.apps.calendar.validators.models import SpaceCalendarAccessModel


@dataclass
class AuthCodeLinkProtocol:
    """
    Step-component output data type
    """

    auth_code_link: str


@dataclass(config=ArbitraryValidationConfig)
class SingleSpaceCalendarAccessProtocol:
    """
    Step-component output data type
    """

    access_details: Optional[SpaceCalendarAccessModel]


@dataclass(config=ArbitraryValidationConfig)
class MultipleSpaceCalendarAccessProtocol:
    """
    Step-component output data type
    """

    access_details: List[SpaceCalendarAccessModel]


@dataclass
class CalendarEventsProtocol:
    """
    Step-component output data type
    """

    calendar_events: List[CalendarEventModel]


@dataclass
class WebhookPayloadProtocol:
    """
    Step-component output data type
    """

    is_saved: bool
    calendar_events: List[CalendarEventModel]


@dataclass
class CalendarNotificationProtocol:
    """
    Step-component output data type
    """

    is_created: bool = Field(False)
    is_closed: bool = Field(False)


@dataclass(config=ArbitraryValidationConfig)
class CalendarProtocol:
    """
    Step-component output data type
    """

    calendar: Optional[CalendarModel]


@dataclass(config=ArbitraryValidationConfig)
class CalendarsProtocol:
    """
    Step-component output data type
    """

    calendars: List[CalendarModel]


@dataclass(config=ArbitraryValidationConfig)
class DeletedCalendarsProtocol:
    """
    Step-component output data type
    """

    calendars: List[CalendarModel]


@dataclass(config=ArbitraryValidationConfig)
class CalendarClientProtocol:
    """
    Step-component output data type
    """

    client: Client


@dataclass(config=ArbitraryValidationConfig)
class CalendarClientsProtocol:
    """
    Step-component output data type
    """

    clients: List[MultipleCalendarClientsModel]


@dataclass
class SpacesCalendarDataProtocol:
    """
    Step-component output data type
    """

    calendar_data: List[CalendarDataModel]
