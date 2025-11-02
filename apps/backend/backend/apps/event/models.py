"""
backend.apps.event.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.event.types import (
    EventTypes,
    EventStatuses,
    EventNames,
    EventScopes,
)


class EventNotification(BaseModel):
    """
    Event notification model
    """

    model_config = ConfigDict(use_enum_values=True)

    event_notification_id: PositiveInt
    account_id: PositiveInt
    venue_id: Optional[PositiveInt] = None
    space_id: Optional[PositiveInt] = None
    booking_id: Optional[PositiveInt] = None
    event_name: EventNames
    event_type: EventTypes
    event_status: EventStatuses
    is_read: bool
    is_deleted: bool


class EventModel(BaseModel):
    """
    Event model
    """

    model_config = ConfigDict(use_enum_values=True)

    event_id: PositiveInt
    event_name: EventNames
    event_scope: EventScopes
    event_type: EventTypes
    email: bool
    sms: bool
    is_vendor: bool
    is_booker: bool
    is_editable: bool
