"""
backend.apps.event.mutations.clear_all_notifications
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.event.signals.listed import Listed
from backend.apps.event.stores.clear_all_notifications import (
    ClearAllNotifications,
)
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.utils.graphql_request_context import GraphQLRequestContext


def clear_all_notifications_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'clear_all_notifications': ClearAllNotifications(
                    request=request
                ),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'clear_all_notifications': [
                        'extracted_venue_id',
                        'db_connected',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.clear_all_notifications')
@ChainWrapper
async def clear_all_notifications(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to clear all user notifications (soft delete).
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await clear_all_notifications_flow(conn, ctx).resolved(intro)
    return outro.response
