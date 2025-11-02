"""
backend.apps.venue_service.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    AllVenueServicesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_venue_services: VenueServicesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump()
            for record in self._all_venue_services.venue_services
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
