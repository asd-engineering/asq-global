"""
backend.apps.account.resolvers.specific_account
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.signals.read import Read
from backend.apps.account.stores.specific_account import (
    SpecificVendorAccountByBookingId,
    SpecificBookerAccountByBookingId,
)
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _vendor_account_reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'account': SpecificVendorAccountByBookingId(),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    'account': ['db_connected', 'extracted_booking_id'],
                }
            }
        )
    )


@Resolver('Order.vendor')
@ChainWrapper(read_only=True)
async def resolve_get_order_vendor(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning vendor account information by booking ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _vendor_account_reading_flow(conn).resolved(intro)
    return outro.response


def _booker_account_reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'account': SpecificBookerAccountByBookingId(),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    'account': ['db_connected', 'extracted_booking_id'],
                }
            }
        )
    )


@Resolver('Order.booker')
@ChainWrapper(read_only=True)
async def resolve_get_order_booker(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning booker account information by booking ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _booker_account_reading_flow(conn).resolved(intro)
    return outro.response
