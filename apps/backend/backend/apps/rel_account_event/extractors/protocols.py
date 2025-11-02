"""
backend.apps.rel_account_event.extractors.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.rel_account_event.validators.models import (
    UpdatedUserNotificationModel,
)


@dataclass
class ExtractedUserNotificationPreferencesProtocol:
    """
    Step-component output data type
    """

    notifications: List[UpdatedUserNotificationModel]
