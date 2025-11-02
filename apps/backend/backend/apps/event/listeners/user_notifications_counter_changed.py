"""
backend.apps.event.listeners.user_notifications_counter_changed
"""

import json
from typing import Any

from asyncpg.pool import PoolConnectionProxy

from backend.utils.graphql_subscription_state import GraphQLSubscriptionState


async def user_notifications_counter_changed(
    conn: PoolConnectionProxy,
    pid: int,
    channel: str,
    payload: str,
    **kwargs: Any,
) -> None:
    """
    User notifications update handler. Reacts to the postgres event: `user_notifications_counter_changed`.
    When the user has new notifications, it sets the number of the notifications to the global GraphQL subscriptions
    state.
    """

    if not payload:
        return

    de_serialized_payload = json.loads(payload)
    account_id = de_serialized_payload.get('account_id')
    notifications_counter = de_serialized_payload.get('counter')

    if all([account_id is not None, notifications_counter is not None]):
        GraphQLSubscriptionState().notifications[int(account_id)] = int(
            notifications_counter
        )
