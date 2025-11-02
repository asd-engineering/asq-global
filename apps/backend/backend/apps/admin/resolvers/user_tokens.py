"""
backend.apps.admin.resolvers.user_tokens
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.admin.signals.access_token_retrieved import (
    AccessTokenRetrieved,
)
from backend.apps.admin.stores.user_access_token import (
    VendorAccessToken,
    CustomerAccessToken,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def tokens_retrieving(
    connection: PoolConnectionProxy,
    request: GraphQLRequestContext,
    is_vendor: bool,
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'access_token': VendorAccessToken(request=request)
                if is_vendor
                else CustomerAccessToken(request=request),
                'access_token_retrieved': AccessTokenRetrieved(),
                'db_connected': DBConnector(connection),
                'extracted_account_id': ExtractedAccountId(),
            }
        )
        .with_relations(
            {
                'access_token_retrieved': {
                    'access_token': [
                        'db_connected',
                        'extracted_account_id',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_vendor_tokens')
@ChainWrapper(read_only=True)
async def resolve_get_vendor_tokens(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Return access and refresh tokens for the vendor with provided ID.
    Using the tokens the admin can log in as a selected vendor.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await tokens_retrieving(conn, ctx, is_vendor=True).resolved(intro)
    return outro.response


@Resolver('Query.get_customer_tokens')
@ChainWrapper(read_only=True)
async def resolve_get_customer_tokens(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Return access and refresh tokens for the customer with provided ID.
    Using the tokens the admin can log in as a selected vendor.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await tokens_retrieving(conn, ctx, is_vendor=False).resolved(intro)
    return outro.response
