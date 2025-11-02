"""
backend.apps.order_item.validators.protocols
"""

from typing import List

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass


@dataclass
class ValidOrderItemsToDeleteProtocol:
    """
    Step-component output data type
    """

    order_item_to_delete_fields: List[PositiveInt]
