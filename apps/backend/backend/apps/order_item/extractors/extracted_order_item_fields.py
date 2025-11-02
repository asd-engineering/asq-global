"""
backend.apps.order_item.extractors.extracted_order_item_fields
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedOrderItemFields(Flowable):
    """
    IntroProtocol -> ( ExtractedOrderItemFields ) ->
        ExtractedOrderItemFieldsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedOrderItemFieldsProtocol:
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
            order_items = fields.get('order_items', [])
            return ExtractedOrderItemFieldsProtocol(
                order_item_fields=order_items
            )
