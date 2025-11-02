"""
backend.apps.account.extractors.extracted_social_network
"""

from backend.apps.account.extractors.protocols import (
    ExtractedSocialNetworkProtocol,
)
from backend.apps.base.protocols import IntroProtocol
from backend.reflow import Flowable


class ExtractedSocialNetwork(Flowable):
    """
    IntroProtocol -> ( ExtractedSocialNetwork ) -> ExtractedSocialNetworkProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedSocialNetworkProtocol:
        """
        Producing strongly typed output for other step-components
        """

        network = self._intro.request.match_info.get('network')
        return ExtractedSocialNetworkProtocol(network=network, auth_flow=None)
