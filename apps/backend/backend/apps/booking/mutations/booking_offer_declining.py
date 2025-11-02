"""
backend.apps.booking.mutations.booking_offer_declining
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_cancellation_fields import (
    ExtractedBookingCancellationFields,
)
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.declined_booking import DeclinedOfferProposal
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.booking.validators.allowed_declining import (
    AllowedBookingOfferDeclining,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def declining_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Flow for booking request declining by vendor
    """

    return (
        Reflow()
        .with_components(
            {
                'allowed_declining': AllowedBookingOfferDeclining(),
                'db_connected': DBConnector(connection),
                'declined_offer': DeclinedOfferProposal(),
                'extracted_booking_id': ExtractedBookingId(),
                'extracted_cancellation_fields': ExtractedBookingCancellationFields(),
                'read': Read(),
                'specific_booking': SpecificBooking(),
                'specific_order': SpecificOrderByBookingId(),
            }
        )
        .with_relations(
            {
                'read': {
                    # decline the booking offer
                    'declined_offer': [
                        'db_connected',
                        'extracted_cancellation_fields',
                        {
                            # get the booking
                            'specific_booking': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            # check if the booking offer can be declined
                            'allowed_declining': [
                                'specific_booking',
                                {
                                    'specific_order': [
                                        'extracted_booking_id',
                                        'db_connected',
                                    ],
                                },
                            ],
                        },
                    ]
                }
            }
        )
    )


@Resolver('Mutation.offer_decline_by_customer')
@ChainWrapper
async def offer_decline_by_customer(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for declining the booking offer
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await declining_flow(conn).resolved(intro)
    return outro.response
