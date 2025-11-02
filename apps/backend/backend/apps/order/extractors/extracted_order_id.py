"""
backend.apps.order.extractors.extracted_order_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.reflow import Flowable


class ExtractedOrderId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedOrderId ) -> ExtractedOrderIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedOrderIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        context = self._graph_intro.context
        order_id = request.get('order_id') or context.get('order_id')

        return ExtractedOrderIdProtocol(order_id=order_id)
