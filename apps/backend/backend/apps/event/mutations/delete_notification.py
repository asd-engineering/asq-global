"""
backend.apps.event.mutations.delete_notification
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.event.extractors.extracted_event_notification_id import (
    ExtractedEventNotificationId,
)
from backend.apps.event.signals.deleted_notification import (
    DeletedNotificationSignal,
)
from backend.apps.event.stores.deleted_notification import DeletedNotification
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def delete_notification_flow(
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
                'deleted': DeletedNotificationSignal(),
                'deleted_notification': DeletedNotification(request=request),
                'extracted_event_notification_id': ExtractedEventNotificationId(),
            }
        )
        .with_relations(
            {
                'deleted': {
                    'deleted_notification': [
                        'db_connected',
                        'extracted_event_notification_id',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.delete_notification')
@ChainWrapper
async def delete_notification(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to handle notification deletion (soft delete).
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await delete_notification_flow(conn, ctx).resolved(intro)
    return outro.response
