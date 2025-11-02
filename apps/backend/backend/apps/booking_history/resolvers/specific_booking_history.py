"""
backend.apps.booking_history.resolvers.specific_booking_history
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking_history.signals.listed import Listed
from backend.apps.booking_history.stores.specific_booking_history import (
    SpecificBookingHistory,
)
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _booking_history_reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'listed': Listed(),
                'specific_booking_history': SpecificBookingHistory(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'specific_booking_history': [
                        'db_connected',
                        'extracted_booking_id',
                    ],
                }
            }
        )
    )


@Resolver('Booking.booking_history')
@ChainWrapper(read_only=True)
async def resolve_get_booking_history(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific booking history information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _booking_history_reading_flow(conn).resolved(intro)
    return outro.response
