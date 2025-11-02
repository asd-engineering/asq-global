"""
backend.apps.collection.signals.updated
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.reflow import Flowable


class Updated(Flowable):
    """
    CollectionProtocol |
    AllCollectionSocialMediaProtocol -> ( Updated ) -> GraphOutroProtocol
    """

    # Inputs
    _collection: CollectionProtocol
    _collection_social_media: AllCollectionSocialMediaProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._collection.collection.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
