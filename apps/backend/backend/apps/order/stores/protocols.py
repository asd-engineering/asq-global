"""
backend.apps.order.stores.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.order.models import OrderModel


@dataclass(config=ArbitraryValidationConfig)
class OrderProtocol:
    """
    Step-component output data type
    """

    order: OrderModel
