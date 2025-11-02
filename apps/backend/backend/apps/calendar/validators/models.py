"""
backend.apps.calendar.validators.models
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, PositiveInt, Field

from backend.apps.calendar.models import (
    CalendarNotificationModel,
    CalendarChannelModel,
)
from backend.apps.calendar.types import CalendarProviderType


class CalendarRequestFields(BaseModel):
    """
    Calendar request fields input validation model
    """

    auth_code: Optional[str] = Field(None, max_length=32, min_length=32)
    calendar_id: Optional[str] = None
    space_id: Optional[PositiveInt] = None
    redirect_url: Optional[str] = None
    provider_name: Optional[CalendarProviderType] = None
    state_token: Optional[str] = None
    has_rollback_selected: Optional[bool] = False


class SpaceCalendarAccessModel(BaseModel):
    """
    Validation model for calendar tokens
    """

    space_calendar_access_id: Optional[PositiveInt] = None
    account_id: Optional[PositiveInt] = None
    space_id: Optional[PositiveInt] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_expiration: Optional[datetime] = None
    profile_id: Optional[str] = None
    provider_name: Optional[CalendarProviderType] = None
    provider_service: Optional[str] = None


class CalendarNotificationDetailsModel(BaseModel):
    """
    Validation model for calendar notification
    """

    notification: CalendarNotificationModel
    channel: CalendarChannelModel
