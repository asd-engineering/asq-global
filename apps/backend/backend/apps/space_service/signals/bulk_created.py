"""
backend.apps.space_service.signals.bulk_created
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.reflow import Flowable


class BulkCreated(Flowable):
    """
    SpaceServicesProtocol -> (
        BulkCreated
    ) -> GraphOutroProtocol
    """

    # Inputs
    _bulk_created_space_services: SpaceServicesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump()
            for record in self._bulk_created_space_services.space_services
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
