"""
backend.apps.order_item.extractors.extracted_order_items_to_delete
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemsToDeleteProtocol,
)

from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedOrderItemsToDelete(Flowable):
    """
    IntroProtocol -> ( ExtractedOrderItemsToDelete ) ->
        ExtractedOrderItemsToDeleteProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedOrderItemsToDeleteProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            order_items_to_delete = fields.get('order_items_to_delete')
            return ExtractedOrderItemsToDeleteProtocol(
                order_item_to_delete_fields=order_items_to_delete
            )
