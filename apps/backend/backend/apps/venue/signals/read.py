"""
backend.apps.venue.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    VenueProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _venue: VenueProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._venue.venue.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
