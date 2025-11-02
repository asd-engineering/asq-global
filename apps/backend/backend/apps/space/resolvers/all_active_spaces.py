"""
backend.apps.space.resolvers.all_active_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.signals.listed import Listed
from backend.apps.space.stores.spaces import AllActiveSpaces
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def listing_flow(
    connection: PoolConnectionProxy, include_highlighted: bool
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_active_spaces': AllActiveSpaces(
                    include_highlighted=include_highlighted
                ),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_active_spaces': 'db_connected',
                },
            }
        )
    )


@Resolver('Query.get_all_active_spaces')
@ChainWrapper(read_only=True)
async def get_all_active_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all active spaces except highlighted.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await listing_flow(conn, include_highlighted=False).resolved(intro)
    return outro.response


@Resolver('Query.get_all_spaces')
@ChainWrapper(read_only=True)
async def get_all_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all active spaces.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await listing_flow(conn, include_highlighted=True).resolved(intro)
    return outro.response
