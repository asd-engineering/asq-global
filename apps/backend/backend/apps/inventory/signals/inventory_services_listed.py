"""
backend.apps.inventory.signals.inventory_services_listed
"""

from backend.reflow import Flowable
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.inventory.stores.protocols import InventoryServicesProtocol


class InventoryServicesListed(Flowable):
    """
    InventoryServicesProtocol -> (
        InventoryServicesListed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _all_inventory_services: InventoryServicesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        records = self._all_inventory_services.inventory_service_records
        response = [record.model_dump() for record in records]

        return GraphOutroProtocol(response=response, is_ready=True)
