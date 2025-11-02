"""
backend.apps.order_item.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    OrderItemsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_order_items: OrderItemsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump() for record in self._all_order_items.order_items
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
