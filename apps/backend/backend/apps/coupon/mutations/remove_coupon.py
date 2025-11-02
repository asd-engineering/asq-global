"""
backend.apps.coupon.mutations.remove_coupon
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coupon.extractors.extracted_coupon_id import (
    ExtractedCouponId,
)
from backend.apps.coupon.signals.read import Read
from backend.apps.coupon.stores.removed_coupon import RemovedCoupon
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def coupon_removing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """
    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_coupon_id': ExtractedCouponId(),
                'read': Read(),
                'removed_coupon': RemovedCoupon(request=request),
            }
        )
        .with_relations(
            {
                'read': {
                    'removed_coupon': [
                        'db_connected',
                        'extracted_coupon_id',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.remove_coupon')
@ChainWrapper
async def remove_coupon(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of applying coupon code.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await coupon_removing_flow(conn, ctx).resolved(intro)
    return outro.response
