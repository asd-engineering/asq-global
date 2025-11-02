"""
backend.apps.order.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    OrderProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _specific_order: OrderProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._specific_order.order.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
