"""
backend.apps.admin.resolvers.vendors_listing
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.signals.listed import Listed
from backend.apps.admin.stores.all_vendors import AllVendors
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def vendors_listing(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_vendors': AllVendors(request=request),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations({'listed': {'all_vendors': 'db_connected'}})
    )


@Resolver('Query.get_vendors')
@ChainWrapper(read_only=True)
async def get_vendors(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of fetching all vendors details for the admin panel.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await vendors_listing(conn, ctx).resolved(intro)
    return outro.response
