"""
backend.apps.booking.resolvers.get_bookings
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_overview_filter import (
    ExtractedBookingOverviewFilter,
)
from backend.apps.booking.signals.listed import Listed
from backend.apps.booking.stores.all_bookings import AllUserBookings
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def booking_listing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_bookings': AllUserBookings(request=request),
                'db_connected': DBConnector(connection),
                'extracted_booking_overview_filter': ExtractedBookingOverviewFilter(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_bookings': [
                        'extracted_booking_overview_filter',
                        'db_connected',
                    ],
                }
            }
        )
    )


@Resolver('Query.get_bookings')
@ChainWrapper(read_only=True)
async def resolve_get_all_user_bookings(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all bookings information for the user.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await booking_listing_flow(conn, ctx).resolved(intro)
    return outro.response
