"""
backend.apps.image.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    ImagesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _all_images: ImagesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [record.model_dump() for record in self._all_images.images]
        return GraphOutroProtocol(response=response, is_ready=True)
