"""
backend.apps.rel_account_event.models
"""

from pydantic import PositiveInt, BaseModel, ConfigDict

from backend.apps.event.types import EventNames


class UserEventModel(BaseModel):
    """
    Event model
    """

    model_config = ConfigDict(use_enum_values=True)

    account_id: PositiveInt
    event_id: PositiveInt
    event_name: EventNames
    email: bool
    sms: bool
    is_enabled: bool
