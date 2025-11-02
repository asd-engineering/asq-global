"""
backend.apps.account.resolvers.social_network_authorization_url
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_social_authorization_details import (
    ExtractedSocialAuthorizationDetails,
)
from backend.apps.account.stores.social_authorization_url import (
    SocialAuthorizationUrl,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_social_authorization_details': ExtractedSocialAuthorizationDetails(),
                'social_authorization_url': SocialAuthorizationUrl(),
            }
        )
        .with_relations(
            {
                # no signal, the response is returned from the store
                'social_authorization_url': 'extracted_social_authorization_details'
            }
        )
    )


@Resolver('Query.get_social_network_authorization_url')
@ChainWrapper(read_only=True)
async def resolve_get_social_network_authorization_url(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of fetching the social network authorization URL to which the user must be redirected
    to pass the Oauth2 of the selected social network.
    """

    intro = kwargs['intro']

    outro = await _reading_flow().resolved(intro)
    return outro.response
