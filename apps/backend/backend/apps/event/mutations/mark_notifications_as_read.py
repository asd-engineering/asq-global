"""
backend.apps.event.mutations.mark_notifications_as_read
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.event.extractors.extracted_event_notification_ids import (
    ExtractedEventNotificationIds,
)
from backend.apps.event.signals.listed import Listed
from backend.apps.event.stores.listed_notifications import ListedNotifications
from backend.reflow import Reflow
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.utils.graphql_request_context import GraphQLRequestContext


def read_notification_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_event_notification_ids': ExtractedEventNotificationIds(),
                'listed': Listed(),
                'listed_notifications': ListedNotifications(request=request),
            }
        )
        .with_relations(
            {
                'listed': {
                    'listed_notifications': [
                        'db_connected',
                        'extracted_event_notification_ids',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.read_notification')
@ChainWrapper(read_only=True)
async def read_notification(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to handle read notifications.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await read_notification_flow(conn, ctx).resolved(intro)
    return outro.response
