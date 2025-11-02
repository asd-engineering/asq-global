"""
backend.apps.space_top.resolvers.top_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.signals.listed import Listed
from backend.apps.space_top.stores.all_top_spaces import AllTopSpaces
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def listing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_top_spaces': AllTopSpaces(request=request),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {'all_top_spaces': 'db_connected'},
            }
        )
    )


@Resolver('Query.get_top_spaces')
@ChainWrapper(read_only=True)
async def get_top_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning top spaces.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await listing_flow(conn, ctx).resolved(intro)
    return outro.response
