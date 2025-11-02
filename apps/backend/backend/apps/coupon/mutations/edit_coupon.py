"""
backend.apps.coupon.mutations.edit_coupon
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coupon.extractors.extracted_coupon_fields import (
    ExtractedCouponEditFields,
)
from backend.apps.coupon.extractors.extracted_coupon_id import (
    ExtractedCouponId,
)
from backend.apps.coupon.signals.read import Read
from backend.apps.coupon.stores.edited_coupon import EditedCoupon
from backend.apps.coupon.validators.valid_coupon_code import (
    ValidCouponCodeForEditing,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _coupon_editing_flow(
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
                'edited_coupon': EditedCoupon(),
                'extracted_coupon_fields': ExtractedCouponEditFields(),
                'extracted_coupon_id': ExtractedCouponId(),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'read': Read(),
                'valid_coupon_code': ValidCouponCodeForEditing(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'read': {
                    'edited_coupon': [
                        'db_connected',
                        'extracted_coupon_fields',
                        'extracted_coupon_id',
                        'extracted_space_id',
                        'extracted_venue_id',
                        {
                            'valid_coupon_code': [
                                'db_connected',
                                'extracted_coupon_id',
                                'extracted_coupon_fields',
                            ]
                        },
                    ]
                }
            }
        )
    )


@Resolver('Mutation.edit_coupon')
@ChainWrapper
async def edit_coupon(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of editing an existing coupon code.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _coupon_editing_flow(conn, ctx).resolved(intro)
    return outro.response
