"""
backend.apps.event.stores.protocols
"""

from typing import List, Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.booking.models import BookingModel
from backend.apps.event.models import EventNotification, EventModel


@dataclass(config=ArbitraryValidationConfig)
class EventNotificationProtocol:
    """
    Step-component output data type
    """

    event_notification: Optional[EventNotification]


@dataclass(config=ArbitraryValidationConfig)
class EventNotificationsProtocol:
    """
    Step-component output data type
    """

    event_notifications: List[EventNotification]


@dataclass(config=ArbitraryValidationConfig)
class DayOverviewProtocol:
    """
    Step-component output data type
    """

    bookings: List[BookingModel]


@dataclass
class TaskQueueProtocol:
    """
    Typify the output data of the step-component
    """

    is_updated: bool


@dataclass(config=ArbitraryValidationConfig)
class EventsProtocol:
    """
    Step-component output data type
    """

    events: List[EventModel]
