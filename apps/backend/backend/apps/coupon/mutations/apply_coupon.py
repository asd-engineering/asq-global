"""
backend.apps.coupon.mutations.apply_coupon
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coupon.extractors.extracted_coupon_code import (
    ExtractedCouponCode,
)
from backend.apps.coupon.signals.read import Read
from backend.apps.coupon.stores.applied_coupon import AppliedCoupon
from backend.apps.coupon.validators.valid_coupon_code import ValidCouponCode
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def coupon_applying_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'applied_coupon': AppliedCoupon(request=request),
                'db_connected': DBConnector(connection),
                'extracted_coupon_code': ExtractedCouponCode(),
                'extracted_space_id': ExtractedSpaceId(),
                'read': Read(),
                'valid_coupon_code': ValidCouponCode(request=request),
            }
        )
        .with_relations(
            {
                'read': {
                    'applied_coupon': [
                        'db_connected',
                        {
                            'valid_coupon_code': [
                                'db_connected',
                                'extracted_coupon_code',
                                'extracted_space_id',
                            ]
                        },
                    ]
                }
            }
        )
    )


@Resolver('Mutation.apply_coupon')
@ChainWrapper
async def apply_coupon(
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

    outro = await coupon_applying_flow(conn, ctx).resolved(intro)
    return outro.response
