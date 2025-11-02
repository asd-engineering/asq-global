"""
backend.apps.inventory.extractors.extracted_inventory_service
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.inventory.extractors.protocols import (
    ExtractedInventoryServiceProtocol,
)
from backend.reflow import Flowable


class ExtractedInventoryService(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedInventoryService
    ) -> ExtractedInventoryServiceProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedInventoryServiceProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        context = self._graph_intro.context

        inventory_service_fields = (
            request.get('inventory_service')
            or context.get('inventory_service')
            or {}
        )

        return ExtractedInventoryServiceProtocol(
            inventory_service_fields=inventory_service_fields
        )
