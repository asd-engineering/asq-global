"""
backend.apps.social_media.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.social_media.stores.protocols import AllSocialMediaProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    AllSocialMediaProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _social_media: AllSocialMediaProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            media.model_dump() for media in self._social_media.social_media
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
