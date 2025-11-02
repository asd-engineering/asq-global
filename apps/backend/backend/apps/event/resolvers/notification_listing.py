"""
backend.apps.event.resolvers.notification_listing
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.event.signals.listed import Listed
from backend.apps.event.stores.all_notifications import AllNotifications
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def notifications_listing(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_notifications': AllNotifications(request=request),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_notifications': [
                        'db_connected',
                        'extracted_venue_id',
                    ],
                }
            }
        )
    )


@Resolver('Query.get_notifications')
@ChainWrapper(read_only=True)
async def resolve_all_user_notification(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge listing notifications for the current user.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await notifications_listing(conn, ctx).resolved(intro)
    return outro.response
