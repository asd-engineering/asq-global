"""
backend.apps.account.extractors.extracted_social_authorization_details
"""

from backend.apps.account.extractors.protocols import (
    ExtractedSocialNetworkProtocol,
)
from backend.apps.base.protocols import GraphIntroProtocol
from backend.reflow import Flowable


class ExtractedSocialAuthorizationDetails(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedSocialAuthorizationDetails
    ) -> ExtractedSocialNetworkProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedSocialNetworkProtocol:
        """
        Producing strongly typed output for other step-components
        """

        auth_flow = self._graph_intro.request.get('auth_flow')
        social_network_name = self._graph_intro.request.get('social_network')
        return ExtractedSocialNetworkProtocol(
            network=social_network_name, auth_flow=auth_flow
        )
