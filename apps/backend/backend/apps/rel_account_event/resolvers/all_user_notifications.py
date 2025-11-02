"""
backend.apps.rel_account_event.resolvers.all_user_notifications
"""

from typing import Any, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.rel_account_event.signals.listed import Listed
from backend.apps.rel_account_event.stores.all_user_system_notifications import (
    AllUserSystemNotifications,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_user_system_notifications': AllUserSystemNotifications(
                    request=request
                ),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_user_system_notifications': [
                        'db_connected',
                    ],
                }
            }
        )
    )


@Resolver('Query.get_all_user_system_notifications')
@ChainWrapper(read_only=True)
async def resolve_get_all_user_notification(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Any:
    """
    Resolver in charge listing system notifications for the current user.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn, ctx).resolved(intro)
    return outro.response
