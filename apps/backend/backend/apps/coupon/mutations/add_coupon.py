"""
backend.apps.coupon.mutations.add_coupon
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coupon.extractors.extracted_coupon_fields import (
    ExtractedCouponCreationFields,
)
from backend.apps.coupon.signals.read import Read
from backend.apps.coupon.stores.added_coupon import AddedCoupon
from backend.apps.coupon.validators.valid_coupon_code import (
    ValidCouponCodeForCreation,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _coupon_adding_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'added_coupon': AddedCoupon(),
                'db_connected': DBConnector(connection),
                'extracted_coupon_fields': ExtractedCouponCreationFields(),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'read': Read(),
                'valid_coupon_code': ValidCouponCodeForCreation(),
            }
        )
        .with_relations(
            {
                'read': {
                    'added_coupon': [
                        'db_connected',
                        'extracted_coupon_fields',
                        'extracted_space_id',
                        'extracted_venue_id',
                        {
                            'valid_coupon_code': [
                                'db_connected',
                                'extracted_coupon_fields',
                                'extracted_space_id',
                                'extracted_venue_id',
                            ]
                        },
                    ]
                }
            }
        )
    )


@Resolver('Mutation.add_coupon')
@ChainWrapper
async def add_coupon(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of adding a new coupon code.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _coupon_adding_flow(conn).resolved(intro)
    return outro.response
