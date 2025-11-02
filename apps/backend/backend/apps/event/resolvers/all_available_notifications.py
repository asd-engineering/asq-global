"""
backend.apps.event.resolvers.all_available_notifications
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.event.signals.listed import ListedSystemEvents
from backend.apps.event.stores.all_system_notifications import (
    AllSystemNotifications,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_system_notifications': AllSystemNotifications(),
                'db_connected': DBConnector(connection),
                'listed': ListedSystemEvents(),
            }
        )
        .with_relations(
            {
                'listed': {'all_system_notifications': 'db_connected'},
            }
        )
    )


@Resolver('Query.get_system_notifications')
@ChainWrapper(read_only=True)
async def resolve_get_available_notifications(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge listing all system notification events.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn).resolved(intro)
    return outro.response
