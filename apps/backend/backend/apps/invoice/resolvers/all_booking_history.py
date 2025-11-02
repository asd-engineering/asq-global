"""
backend.apps.invoice.resolvers.all_booking_history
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
from backend.apps.invoice.signals.booking_financial_history_listed import (
    BookingFinancialHistoryListed,
)
from backend.apps.invoice.stores.all_invoices import AllInvoicesByBookingId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def all_booking_financial_history_listing(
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
                'all_invoices_by_booking_id': AllInvoicesByBookingId(
                    request=request
                ),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'listed': BookingFinancialHistoryListed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_invoices_by_booking_id': [
                        'extracted_booking_id',
                        'db_connected',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_booking_invoices_history')
@ChainWrapper(read_only=True)
async def get_booking_invoices_history(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Get all finance history for a booking with provided ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await all_booking_financial_history_listing(conn, ctx).resolved(
        intro
    )
    return outro.response
