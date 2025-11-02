"""
backend.apps.account.mutations.access_token_retrieving
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_token import ExtractedEmailToken
from backend.apps.account.signals.access_token_retrieved import (
    AccessTokenRetrieved,
)
from backend.apps.account.stores.access_token import AccessTokenByEmailToken
from backend.apps.account.stores.account_last_seen import AccountLastSeen
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _retrieving_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'access_token': AccessTokenByEmailToken(request=request),
                'access_token_retrieved': AccessTokenRetrieved(),
                'db_connected': DBConnector(connection),
                'extracted_email_token': ExtractedEmailToken(),
                'last_seen': AccountLastSeen(),
            }
        )
        .with_relations(
            {
                'access_token_retrieved': {
                    # get access and refresh tokens by the email token
                    'access_token': [
                        'db_connected',
                        'extracted_email_token',
                    ],
                    # register the login action to the ts_last_seen column
                    'last_seen': [
                        'db_connected',
                        'access_token',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.get_access_tokens')
@ChainWrapper(read_only=True)
async def get_access_tokens(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of retrieving access tokens for the user by the short token provided
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _retrieving_flow(conn, ctx).resolved(intro)
    return outro.response
