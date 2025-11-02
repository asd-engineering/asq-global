"""
backend.apps.admin.resolvers.all_payouts
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.admin.signals.all_booking_payouts_listed import (
    AllBookingPayoutsListed,
)
from backend.apps.admin.stores.all_booking_payouts import AllBookingPayouts
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def bookings_listing(
    connection: PoolConnectionProxy,
    request: GraphQLRequestContext,
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_booking_payouts': AllBookingPayouts(request=request),
                'db_connected': DBConnector(connection),
                'listed': AllBookingPayoutsListed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_booking_payouts': 'db_connected',
                }
            }
        )
    )


@Resolver('Query.all_payouts')
@ChainWrapper(read_only=True)
async def resolve_all_payouts(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    List all bookings with payouts (for admin).
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await bookings_listing(conn, ctx).resolved(intro)
    return outro.response
