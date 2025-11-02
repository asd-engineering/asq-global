"""
backend.apps.collection.signals.created
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.apps.image.stores.protocols import ImagesProtocol
from backend.reflow import Flowable


class Created(Flowable):
    """
    CollectionProtocol |
    AllCollectionSocialMediaProtocol |
    ImagesProtocol -> ( Created ) -> GraphOutroProtocol
    """

    # Inputs
    _collection: CollectionProtocol
    _collection_social_media: AllCollectionSocialMediaProtocol
    _images: ImagesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._collection.collection.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
