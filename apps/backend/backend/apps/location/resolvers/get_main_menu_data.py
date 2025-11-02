"""
backend.apps.location.resolvers.get_main_menu_data
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.location.signals.listed import ListedPopularLocations
from backend.apps.location.stores.all_popular_locations import (
    AllPopularLocations,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing_flow(
    connection: PoolConnectionProxy,
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_popular_locations': AllPopularLocations(),
                'db_connected': DBConnector(connection),
                'listed': ListedPopularLocations(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_popular_locations': 'db_connected',
                }
            }
        )
    )


@Resolver('Query.get_main_menu_data')
@ChainWrapper(read_only=True)
async def resolve_get_main_menu_data(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a data for the main menu (most popular cities and regions).
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn).resolved(intro)
    return outro.response
