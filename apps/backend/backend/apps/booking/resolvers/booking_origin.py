"""
backend.apps.booking.resolvers.booking_origin
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.original_booking import OriginalBooking
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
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
                'original_booking': OriginalBooking(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    # get original booking by the origin ID (recursively)
                    'original_booking': [
                        'db_connected',
                        'extracted_booking_id',
                    ],
                }
            }
        )
    )


@Resolver('Booking.origin')
@ChainWrapper(read_only=True)
async def resolve_booking_origin(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning original booking information for the change requests.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await booking_reading_flow(conn).resolved(intro)
    return outro.response
