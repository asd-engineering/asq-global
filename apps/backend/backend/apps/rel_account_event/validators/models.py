"""
backend.apps.rel_account_event.validators.models
"""

from pydantic import BaseModel, PositiveInt


class UpdatedUserNotificationModel(BaseModel):
    """
    Event model updated user notification preferences
    """

    event_id: PositiveInt
    is_enabled: bool
