"""
backend.apps.space_feature.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space_feature.stores.protocols import (
    SpaceFeaturesProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    SpaceFeaturesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_space_features: SpaceFeaturesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump()
            for record in self._all_space_features.space_features
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
