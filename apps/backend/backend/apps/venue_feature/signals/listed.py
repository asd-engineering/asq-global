"""
backend.apps.venue_feature.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.venue_feature.stores.protocols import VenueFeaturesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    VenueFeaturesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_venue_features: VenueFeaturesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            feature.model_dump()
            for feature in self._all_venue_features.venue_features
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
