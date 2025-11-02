"""
backend.apps.space.signals.favored
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space.stores.protocols import FavoredSpaceProtocol
from backend.reflow import Flowable


class Favored(Flowable):
    """
    FavoredSpaceProtocol -> ( Favored ) -> GraphOutroProtocol
    """

    # Inputs
    _favored_space: FavoredSpaceProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {
            field: getattr(self._favored_space, field)
            for field in self._favored_space.__dataclass_fields__
        }

        return GraphOutroProtocol(response=response, is_ready=True)
