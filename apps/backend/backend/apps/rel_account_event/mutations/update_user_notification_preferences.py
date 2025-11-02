"""
backend.apps.rel_account_event.mutations.update_user_notification_preferences
"""

from typing import Any, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.rel_account_event.extractors.extracted_user_notification_preferences import (
    ExtractedUserNotificationPreferences,
)
from backend.apps.rel_account_event.signals.listed import Listed
from backend.apps.rel_account_event.stores.updated_user_notification_preferences import (
    UpdatedUserNotificationPreferences,
)
from backend.reflow import Reflow
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.utils.graphql_request_context import GraphQLRequestContext


def _updating_flow(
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
                'extracted_user_notification_preferences': ExtractedUserNotificationPreferences(),
                'listed': Listed(),
                'updated_user_notification_preferences': UpdatedUserNotificationPreferences(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'listed': {
                    'updated_user_notification_preferences': [
                        'db_connected',
                        'extracted_user_notification_preferences',
                    ]
                },
            }
        )
    )


@Resolver('Mutation.update_user_notification_preferences')
@ChainWrapper
async def update_user_notification_preferences(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Any:
    """
    Mutation to update user notification preferences.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _updating_flow(conn, ctx).resolved(intro)
    return outro.response
