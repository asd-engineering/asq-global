"""
backend.apps.booking_account.stores.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.account.models import AccountModel
from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class BookingAccountProtocol:
    """
    Step-component output data type
    """

    booker: Optional[AccountModel] = None
    payer: Optional[AccountModel] = None
