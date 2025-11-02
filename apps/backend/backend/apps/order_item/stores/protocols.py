"""
backend.apps.order_item.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.order_item.models import OrderItemModel


@dataclass(config=ArbitraryValidationConfig)
class OrderItemsProtocol:
    """
    Step-component output data type
    """

    order_items: List[OrderItemModel]


@dataclass
class CalculatedSpacePriceProtocol:
    """
    Step-component output data type
    """

    space_price: float
