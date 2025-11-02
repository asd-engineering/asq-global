"""
backend.apps.collection_social_media.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    AllCollectionSocialMediaProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _social_media: AllCollectionSocialMediaProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            media.model_dump() for media in self._social_media.social_media
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
