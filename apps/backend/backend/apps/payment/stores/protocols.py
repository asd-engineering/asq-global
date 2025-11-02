"""
backend.apps.payment.stores.protocols
"""

from datetime import datetime
from typing import Optional

from mollie.api.client import Client as MollieClient
from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class PaymentServiceProtocol:
    """
    Step-component output data type
    """

    client: MollieClient


@dataclass
class PaymentLinkProtocol:
    """
    Step-component output data type
    """

    link: Optional[str]
    payment_id: Optional[str]
    expiration_date: Optional[datetime]
    is_created: bool
    amount: float
    redirect_url: Optional[str]


@dataclass
class UpdatedPaymentDeadlineProtocol:
    """
    Step-component output data type
    """

    is_updated: bool


@dataclass
class PaymentInfoProtocol:
    """
    Step-component output data type
    """

    payment_status: str
    order_id: PositiveInt
    booking_id: PositiveInt
    total_paid: Optional[float]
    is_refund: bool = False
