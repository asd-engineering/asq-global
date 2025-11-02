"""
backend.apps.venue_service.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.venue_service.stores.protocols import VenueServiceProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    VenueServiceProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _specific_venue_service: VenueServiceProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._specific_venue_service.venue_service.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
