"""
backend.apps.order_item.resolvers.all_order_items
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.order.extractors.extracted_order_id import ExtractedOrderId
from backend.apps.order_item.signals.listed import Listed
from backend.apps.order_item.stores.all_order_items import (
    AllOrderItemsByOrderId,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_order_items': AllOrderItemsByOrderId(),
                'db_connected': DBConnector(connection),
                'extracted_order_id': ExtractedOrderId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_order_items': [
                        'db_connected',
                        'extracted_order_id',
                    ]
                }
            }
        )
    )


@Resolver('Order.order_items')
@ChainWrapper(read_only=True)
async def resolve_order_items_listing(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning order items information by order ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await listing_flow(conn).resolved(intro)
    return outro.response
