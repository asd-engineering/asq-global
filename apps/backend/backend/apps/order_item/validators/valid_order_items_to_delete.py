"""
backend.apps.order_item.validators.valid_order_items_to_delete
"""

from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemsToDeleteProtocol,
)
from backend.apps.order_item.validators.protocols import (
    ValidOrderItemsToDeleteProtocol,
)
from backend.reflow import Flowable


class ValidOrderItemsToDelete(Flowable):
    """
    ExtractedOrderItemsToDeleteProtocol -> (
        ValidOrderItemsToDelete
    ) -> ValidOrderItemsToDeleteProtocol
    """

    # Inputs
    _extracted_order_items_to_delete: ExtractedOrderItemsToDeleteProtocol

    async def output(self) -> ValidOrderItemsToDeleteProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = (
            self._extracted_order_items_to_delete.order_item_to_delete_fields
        )
        if not fields:
            return ValidOrderItemsToDeleteProtocol(
                order_item_to_delete_fields=[]
            )
        return ValidOrderItemsToDeleteProtocol(
            order_item_to_delete_fields=fields
        )
