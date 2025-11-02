"""
backend.apps.account.stores.social_authorization_url
"""

from backend.apps.account.extractors.protocols import (
    ExtractedSocialNetworkProtocol,
)
from backend.apps.account.social_network_clients import NETWORK_CLIENTS
from backend.apps.base.protocols import GraphOutroProtocol
from backend.main import settings
from backend.reflow import Flowable


class SocialAuthorizationUrl(Flowable):
    """
    ExtractedSocialNetworkProtocol -> ( SocialAuthorizationUrl ) -> GraphOutroProtocol
    """

    # Inputs
    _extracted_social_network_details: ExtractedSocialNetworkProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        auth_flow_name = self._extracted_social_network_details.auth_flow
        social_network_name = (
            self._extracted_social_network_details.network.value
        )
        social_network_client = NETWORK_CLIENTS.get(
            social_network_name, {}
        ).get('client')
        social_network_access_scope = NETWORK_CLIENTS.get(
            social_network_name, {}
        ).get('scope')

        redirect_url_parameter = (
            NETWORK_CLIENTS.get(social_network_name, {})
            .get('redirect_url_additional_parameters', {})
            .get(auth_flow_name, '')
        )
        additional_kwargs = NETWORK_CLIENTS.get(social_network_name, {}).get(
            'additional_kwargs'
        )
        additional_kwargs['state'] = auth_flow_name.value
        authorization_url = social_network_client.get_authorize_url(
            # https://asq.global?authPopup=login
            redirect_uri=f'{settings.SITE_URL}/{redirect_url_parameter}',
            scope=social_network_access_scope,
            **additional_kwargs,
        )

        return GraphOutroProtocol(
            response={
                'authorization_url': authorization_url,
                'auth_flow': auth_flow_name,
            },
            is_ready=True,
        )
