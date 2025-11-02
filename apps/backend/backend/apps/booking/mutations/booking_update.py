"""
backend.apps.booking.mutations.booking_update
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.extractors.extracted_booking_update_fields import (
    ExtractedBookingUpdateFields,
)
from backend.apps.booking.signals.updated import Updated
from backend.apps.booking.stores.booking_renewal_time import BookingRenewalTime
from backend.apps.booking.stores.updated_booking import UpdatedBooking
from backend.apps.booking.validators.allowed_dispute_opening import (
    AllowedDisputeOpening,
)
from backend.apps.chat.stores.chat_message_sending import ChatMessage
from backend.apps.chat.stores.created_chat import CreatedChat
from backend.apps.chat.stores.prepared_booking_dispute_message import (
    PreparedBookingDisputeMessage,
)
from backend.apps.chat.stores.specific_chat import SpecificBookingChat
from backend.apps.chat.stores.sync_chat_parties import ChatPartiesSynchronizer
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def updating_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'allowed_dispute': AllowedDisputeOpening(),
                'chat_message': ChatMessage(request=request),
                'created_chat': CreatedChat(request=request),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'extracted_booking_fields': ExtractedBookingUpdateFields(),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'prepared_booking_dispute_message': PreparedBookingDisputeMessage(),
                'renewal_time': BookingRenewalTime(),
                'specific_booking_chat': SpecificBookingChat(request=request),
                'sync_chat_parties': ChatPartiesSynchronizer(request=request),
                'updated': Updated(),
                'updated_booking': UpdatedBooking(),
            }
        )
        .with_relations(
            {
                'updated': {
                    # update booking
                    'updated_booking': [
                        'extracted_booking_id',
                        'extracted_booking_fields',
                        'db_connected',
                        {
                            # check if the dispute is opened against the passed booking
                            'allowed_dispute': [
                                'extracted_booking_id',
                                'db_connected',
                            ]
                        },
                        {
                            # check if the booking reservation can be extended
                            'renewal_time': [
                                'extracted_booking_id',
                                'extracted_booking_fields',
                                'db_connected',
                            ]
                        },
                    ],
                    # send a message to the booking chat
                    'chat_message': {
                        'prepared_booking_dispute_message': [
                            {
                                # create booking chat
                                'created_chat': [
                                    'db_connected',
                                    'extracted_booking_id',
                                    'extracted_space_id',
                                    'extracted_venue_id',
                                    {
                                        # synchronize chat participants details
                                        'sync_chat_parties': [
                                            'db_connected',
                                            'extracted_booking_id',
                                            'extracted_space_id',
                                            'extracted_venue_id',
                                        ]
                                    },
                                    {
                                        # get booking chat
                                        'specific_booking_chat': [
                                            'db_connected',
                                            'extracted_booking_id',
                                        ]
                                    },
                                ],
                            },
                            'extracted_booking_fields',
                            'allowed_dispute',
                        ],
                    },
                }
            }
        )
    )


@Resolver('Mutation.update_booking')
@ChainWrapper
async def update_booking(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of booking update.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await updating_flow(conn, ctx).resolved(intro)
    return outro.response
