"""
backend.apps.space_configuration.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    SpaceConfigurationsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_space_configurations: SpaceConfigurationsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump()
            for record in self._all_space_configurations.space_configurations
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
