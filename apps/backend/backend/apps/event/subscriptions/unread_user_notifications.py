"""
backend.apps.event.subscriptions.unread_user_notifications
"""

from asyncio import sleep
from typing import Dict, Any, AsyncGenerator, Optional

from tartiflette import Subscription
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.event.signals.unread_notification_signal import (
    UnreadNotificationSignal,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext
from backend.utils.graphql_subscription_state import GraphQLSubscriptionState


def check_new_user_notifications() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_account_id': ExtractedAccountId(),
                'unread_notification_signal': UnreadNotificationSignal(),
            }
        )
        .with_relations(
            {
                'unread_notification_signal': 'extracted_account_id',
            }
        )
    )


@Subscription('Subscription.unread_notifications', parent_concurrently=True)
async def subscribe_unread_notifications(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Subscription to generate an event stream of the user notifications.
    """

    intro = GraphIntroProtocol(request=args, context=GraphQLRequestContext({}))

    while True:
        outro = await check_new_user_notifications().resolved(intro)
        account_id = outro.response.get('account_id')

        if account_id is not None:
            yield {
                'unread_notifications': {
                    'count': GraphQLSubscriptionState().notifications.get(
                        account_id, 0
                    )
                }
            }
        else:
            yield {'unread_notifications': {'count': 0}}

        await sleep(10)
