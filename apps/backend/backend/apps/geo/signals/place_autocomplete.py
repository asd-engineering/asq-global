"""
backend.apps.geo.signals.place_autocomplete
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.geo.stores.protocols import SuggestedPlacesProtocol
from backend.reflow import Flowable


class PlaceAutocompleteSignal(Flowable):
    """
    SuggestedPlacesProtocol -> ( PlaceAutocompleteSignal ) -> GraphOutroProtocol
    """

    # Inputs
    _suggested_places: SuggestedPlacesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        places = self._suggested_places
        response = {
            'predictions': places.suggested_places,
            'status': places.status,
        }
        return GraphOutroProtocol(response=response, is_ready=True)
