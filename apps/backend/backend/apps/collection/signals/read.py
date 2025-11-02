"""
backend.apps.collection.signals.read
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.reflow import Flowable


class Read(Flowable):
    """
    CollectionProtocol -> ( Read ) -> GraphOutroProtocol
    """

    # Inputs
    _collection: CollectionProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = (
            self._collection.collection.model_dump()
            if self._collection.collection
            else None
        )
        return GraphOutroProtocol(response=response, is_ready=True)
