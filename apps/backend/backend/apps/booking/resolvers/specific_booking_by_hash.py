"""
backend.apps.booking.resolvers.specific_booking_by_hash
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_hash import (
    ExtractedBookingHash,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.specific_booking import SpecificBookingByHash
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
                'read': Read(),
                'extracted_booking_hash': ExtractedBookingHash(),
                'specific_booking': SpecificBookingByHash(),
            }
        )
        .with_relations(
            {
                'read': {
                    # get booking by hash
                    'specific_booking': [
                        'db_connected',
                        'extracted_booking_hash',
                    ],
                }
            }
        )
    )


@Resolver('Query.specific_booking_by_hash')
@ChainWrapper(read_only=True)
async def resolve_get_booking(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning booking information by booking hash.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await booking_reading_flow(conn).resolved(intro)
    return outro.response
