"""
backend.apps.booking_account.resolvers.booking_account
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking_account.signals.read import Read
from backend.apps.booking_account.stores.specific_booking_account import (
    PayerAccountByOrderId,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.order.extractors.extracted_order_id import ExtractedOrderId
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
                'extracted_order_id': ExtractedOrderId(),
                'read': Read(),
                'specific_payer': PayerAccountByOrderId(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_payer': [
                        'db_connected',
                        'extracted_order_id',
                    ]
                }
            }
        )
    )


@Resolver('Order.payer')
@ChainWrapper(read_only=True)
async def resolve_booking_payer(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver for fetching payer information by order ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await reading_flow(conn).resolved(intro)
    return outro.response or None
