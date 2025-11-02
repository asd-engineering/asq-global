"""
backend.apps.booking.resolvers.specific_booking
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.event.types import EventNames
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def booking_reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'read': Read(),
                'specific_booking': SpecificBooking(),
            }
        )
        .with_relations(
            {
                'read': {
                    # get booking by ID
                    'specific_booking': [
                        'db_connected',
                        'extracted_booking_id',
                    ],
                }
            }
        )
    )


@Resolver('Query.specific_booking')
@Resolver('EventNotification.booking')
@ChainWrapper(read_only=True)
async def resolve_get_booking(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning booking information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']
    event_name = intro.request.get('event_name')
    booking_id = intro.request.get('booking_id')

    if (
        event_name
        and event_name
        in (
            EventNames.DAY_OVERVIEW,
            EventNames.FIRST_VENUE_CREATED,
            EventNames.FIRST_SPACE_CREATED,
            EventNames.PAYOUT_DETAILS_SUBMITTED,
            EventNames.SPACE_ACTIVATED,
        )
        or not booking_id
    ):
        return None

    outro = await booking_reading_flow(conn).resolved(intro)
    return outro.response
