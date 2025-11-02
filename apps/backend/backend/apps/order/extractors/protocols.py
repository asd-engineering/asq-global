"""
backend.apps.order.extractors.protocols
"""

from pydantic.dataclasses import dataclass
from pydantic import PositiveInt


@dataclass
class ExtractedOrderIdProtocol:
    """
    Step-component output type
    """

    order_id: PositiveInt
