"""
backend.apps.order_item.extractors.protocols
"""

from typing import Any, Dict, List, Optional

from pydantic.dataclasses import dataclass

from backend.apps.order_item.validators.models import OrderItemInputModel


@dataclass
class ExtractedOrderItemFieldsProtocol:
    """
    Step-component output type
    """

    order_item_fields: List[OrderItemInputModel]


@dataclass
class ExtractedOrderItemsToDeleteProtocol:
    """
    Step-component output type
    """

    order_item_to_delete_fields: Optional[List[Dict[str, Any]]]
