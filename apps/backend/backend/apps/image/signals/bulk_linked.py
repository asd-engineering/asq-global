"""
backend.apps.image.signals.bulk_linked
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.reflow import Flowable


class BulkLinked(Flowable):
    """
    ImagesProtocol -> ( BulkLinked_ ) -> GraphOutroProtocol
    """

    # Inputs
    _linked_images: ImagesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump() for record in self._linked_images.images
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
