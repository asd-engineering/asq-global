"""
backend.apps.space.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space.stores.protocols import SpaceProtocol, SpaceSeoProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    SpaceProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _space: SpaceProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._space.space.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)


class ReadSpaceSeo(Flowable):
    """
    SpaceSeoProtocol -> ( ReadSpaceSeo ) -> GraphOutroProtocol
    """

    # Inputs
    _space_seo: SpaceSeoProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._space_seo.seo.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
