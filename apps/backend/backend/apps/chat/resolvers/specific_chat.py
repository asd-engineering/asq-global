"""
backend.apps.chat.resolvers.specific_chat
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.chat.extractors.extracted_chat_event_name import (
    ExtractedChatEventName,
)
from backend.apps.chat.signals.created import Created
from backend.apps.chat.stores.chat_message_sending import ChatMessage
from backend.apps.chat.stores.created_chat import CreatedChat
from backend.apps.chat.stores.prepared_space_visit_message import (
    PreparedSpaceVisitMessage,
)
from backend.apps.chat.stores.specific_chat import SpecificBookingChat
from backend.apps.chat.stores.sync_chat_parties import ChatPartiesSynchronizer
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.stores.specific_space import SpecificSpaceById
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _specific_chat_reading(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'analytics_webhook': AnalyticsWebhook(request=request),
                'chat_message': ChatMessage(request=request),
                'created_chat': CreatedChat(request=request),
                'created': Created(),
                'db_connected': DBConnector(connection),
                'extracted_account_id': ExtractedAccountId(),
                'extracted_booking_id': ExtractedBookingId(),
                'extracted_chat_event_name': ExtractedChatEventName(),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'prepared_space_visit_message': PreparedSpaceVisitMessage(
                    request=request
                ),
                'specific_booking_chat': SpecificBookingChat(request=request),
                'specific_space': SpecificSpaceById(),
                'sync_chat_parties': ChatPartiesSynchronizer(request=request),
            }
        )
        .with_relations(
            {
                'created': {
                    'sync_chat_parties': [
                        'db_connected',
                        'extracted_booking_id',
                        'extracted_space_id',
                        'extracted_venue_id',
                    ],
                    # first try to get booking chat created before
                    'specific_booking_chat': [
                        'db_connected',
                        'extracted_booking_id',
                    ],
                    # if no such then create
                    'created_chat': [
                        'db_connected',
                        'extracted_booking_id',
                        'extracted_space_id',
                        'extracted_venue_id',
                        'sync_chat_parties',
                        'specific_booking_chat',
                    ],
                    # send system message to the chat (depends on the event type, can be skipped)
                    'chat_message': {
                        'prepared_space_visit_message': [
                            'created_chat',
                            'extracted_chat_event_name',
                            'db_connected',
                            'extracted_space_id',
                        ],
                    },
                    # send space visit request data to Zapier webhook (analytics data)
                    'analytics_webhook': [
                        'created_chat',
                        'extracted_chat_event_name',
                        {
                            'specific_space': [
                                'db_connected',
                                'extracted_account_id',
                                'extracted_space_id',
                            ]
                        },
                    ],
                }
            }
        )
    )


@Resolver('Query.get_chat')
@ChainWrapper(read_only=True)
async def resolve_get_specific_chat(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning chat information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _specific_chat_reading(conn, ctx).resolved(intro)
    return outro.response
