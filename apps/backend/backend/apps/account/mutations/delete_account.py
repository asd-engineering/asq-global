"""
backend.apps.account.mutations.delete_account
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_token import (
    ExtractedAccessToken,
)
from backend.apps.account.signals.deleted import DeletedAccountSignal
from backend.apps.account.stores.deleted_account import DeletedAccount
from backend.apps.account.stores.deleted_auth_token import DeletedAuthToken
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _deleting_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'deleted': DeletedAccountSignal(),
                'deleted_account': DeletedAccount(request=request),
                'deleted_auth_token': DeletedAuthToken(request=request),
                'db_connected': DBConnector(connection),
                'extracted_access_token': ExtractedAccessToken(),
            }
        )
        .with_relations(
            {
                'deleted': {
                    # soft-delete user account
                    'deleted_account': [
                        'db_connected',
                        # logout user (remove tokens from Redis)
                        {'deleted_auth_token': 'extracted_access_token'},
                    ],
                }
            }
        )
    )


@Resolver('Mutation.delete_account')
@ChainWrapper(read_only=True)
async def get_access_tokens(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of soft-deleting user account
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _deleting_flow(conn, ctx).resolved(intro)
    return outro.response
