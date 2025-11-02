"""
backend.apps.rel_account_event.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.rel_account_event.models import UserEventModel


@dataclass(config=ArbitraryValidationConfig)
class UserEventsProtocol:
    """
    Step-component output data type
    """

    events: List[UserEventModel]
