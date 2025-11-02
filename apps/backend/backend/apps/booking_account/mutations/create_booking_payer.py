"""
backend.apps.booking_account.mutations.create_booking_payer
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking_account.extractors.extracted_booking_payer_details import (
    ExtractedBookingPayerDetails,
)
from backend.apps.booking_account.signals.created_payer import CreatedPayer
from backend.apps.booking_account.stores.created_booking_payer import (
    CreatedBookingPayer,
)
from backend.apps.chat.stores.created_chat_tokens import CreatedChatTokens
from backend.apps.chat.stores.updated_chat_participants import (
    UpdatedChatParticipants,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _creating_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'created_payer': CreatedPayer(),
                'created_booking_payer': CreatedBookingPayer(),
                'created_chat_tokens': CreatedChatTokens(),
                'db_connected': DBConnector(connection),
                'extracted_booking_payer_details': ExtractedBookingPayerDetails(),
                'updated_chat_participants': UpdatedChatParticipants(),
            }
        )
        .with_relations(
            {
                'created_payer': {
                    'created_booking_payer': [
                        'db_connected',
                        'extracted_booking_payer_details',
                    ],
                    'created_chat_tokens': [
                        'created_booking_payer',
                        'db_connected',
                    ],
                    'updated_chat_participants': [
                        'db_connected',
                        'created_booking_payer',
                        'created_chat_tokens',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.create_booking_payer')
@ChainWrapper
async def create_booking_payer(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Creating a new account for payer.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _creating_flow(conn).resolved(intro)
    return outro.response
