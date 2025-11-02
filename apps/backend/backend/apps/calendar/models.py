"""
backend.apps.calendar.models
"""

from datetime import datetime
from dateutil import parser
from typing import Optional, Any, Dict, Union, List

import pytz
from pycronofy import Client
from pydantic import (
    BaseModel,
    PositiveInt,
    field_validator,
    ConfigDict,
)

from backend.apps.account.types import LocaleType
from backend.apps.base.validators.annotated_validators import (
    AnyUrlToStr,
    DatetimeToUnix,
)
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.calendar.types import CalendarNotificationType
from backend.apps.order.types import OrderStateTypes


class CalendarModel(BaseModel):
    """
    Validation model for calendar
    """

    model_config = ConfigDict(use_enum_values=True)

    space_calendar_id: Optional[PositiveInt] = None
    account_id: Optional[PositiveInt] = None
    space_id: Optional[PositiveInt] = None
    space_calendar_access_id: Optional[PositiveInt] = None
    calendar_id: str
    calendar_name: Optional[str] = None
    profile_id: str
    profile_name: Optional[str] = None
    profile_locale: Optional[LocaleType] = None
    provider_name: Optional[str] = None
    calendar_deleted: bool
    calendar_readonly: bool = False
    is_synchronized: bool = False
    is_new: bool = False
    ts_last_sync: Optional[DatetimeToUnix] = None
    space_name: Optional[str] = None


class CalendarEventModel(BaseModel):
    """
    Validation model for calendar event
    """

    calendar_id: str
    event_id: Optional[str] = None  # for ASQ Global events only
    event_uid: Optional[str] = None
    summary: Optional[str] = None
    description: Optional[str] = None
    start: Union[datetime, Dict[str, Any], str]
    end: Union[datetime, Dict[str, Any], str]
    deleted: bool
    created: datetime = datetime.now(tz=pytz.utc)
    updated: datetime = datetime.now(tz=pytz.utc)
    attendees: Optional[List[Dict[str, Any]]] = None

    @field_validator('start', 'end')
    def convert_to_datetime(
        cls, v: Union[datetime, Dict[str, Any], str]  # noqa: B902
    ) -> datetime:
        """
        Convert to datetime
        """

        if isinstance(v, datetime):
            return v
        elif isinstance(v, dict):
            """
            {
              "time": "2014-09-13T23:00:00+02:00",
              "tzid": "Europe/Paris"
            }
            """
            return v.get('time')
        elif isinstance(v, str):
            return parser.parse(v)  # '2021-08-14'


class CalendarNotificationModel(BaseModel):
    """
    Validation model for calendar notification
    """

    model_config = ConfigDict(use_enum_values=True)

    type: CalendarNotificationType
    changes_since: Optional[datetime] = None


class CalendarChannelModel(BaseModel):
    """
    Validation model for calendar channel
    """

    channel_id: str
    callback_url: AnyUrlToStr
    filters: Dict[str, Any]
    scheduling_conversations: Dict[str, Any]


class MultipleCalendarClientsModel(BaseModel):
    """
    Validation model for calendar channel
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: Client
    calendar_id: str


class CalendarDataSpaceBookingModel(BaseModel):
    """
    Validation model for space booking for calendar
    """

    space_id: PositiveInt
    space_name: str
    space_main_image: str
    booking_limit: int
    booking_id: PositiveInt
    booking_start: str
    booking_end: str
    slot_start: str
    slot_end: str
    booking_status: BookingStatusTypes
    order_state: OrderStateTypes
    closed_labels: Optional[List[int]] = None

    @field_validator('closed_labels')
    def verify_closed_labels(cls, v):  # noqa: B902
        """
        Verify closed labels. Labels must be in range 0-1440.
        """

        if v:
            for label in v:
                if 0 <= label <= 1440:
                    continue
                else:
                    raise ValueError(
                        'Calendar data closed labels must be in range 0-1440'
                    )
        return v


class CalendarDataSpaceAvailabilityModel(BaseModel):
    """
    Validation model for space availability for calendar
    """

    space_id: PositiveInt
    slot_from: str
    slot_to: str
    slot_name: Optional[str] = None
    slot_description: Optional[str] = None
    is_opened: bool
    closed_labels: Optional[List[int]] = None

    @field_validator('closed_labels')
    def verify_closed_labels(cls, v):  # noqa: B902
        """
        Verify closed labels. Labels must be in range 0-1440.
        """

        if v:
            for label in v:
                if 0 <= label <= 1440:
                    continue
                else:
                    raise ValueError(
                        'Calendar data closed labels must be in range 0-1440'
                    )
        return v


class CalendarDataModel(BaseModel):
    """
    Validation model for calendar data
    """

    day: str
    is_in_current_week: bool
    is_in_another_month: bool
    is_today: bool
    is_day_partially_closed: bool
    is_day_fully_closed: bool
    space_bookings: Optional[List[CalendarDataSpaceBookingModel]] = None
    space_availability: Optional[
        List[CalendarDataSpaceAvailabilityModel]
    ] = None
    is_venue_working_day: bool
