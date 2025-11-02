"""
backend.apps.order.resolvers.booking_order
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.order.signals.read import Read
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def reading_flow(connection: PoolConnectionProxy) -> Reflow:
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
                'specific_order': SpecificOrderByBookingId(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_order': ['db_connected', 'extracted_booking_id'],
                }
            }
        )
    )


@Resolver('Booking.order')
@ChainWrapper(read_only=True)
async def resolve_booking_order(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning order information by booking ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await reading_flow(conn).resolved(intro)
    return outro.response
