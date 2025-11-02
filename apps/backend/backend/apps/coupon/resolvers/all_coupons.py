"""
backend.apps.coupon.resolvers.all_coupons
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coupon.signals.listed import Listed
from backend.apps.coupon.stores.all_coupons import AllVenueCoupons
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _all_venue_coupons_reading_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_coupons': AllVenueCoupons(request=request),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_coupons': ['db_connected', 'extracted_venue_id'],
                }
            }
        )
    )


@Resolver('Query.get_all_venue_coupons')
@ChainWrapper(read_only=True)
async def resolve_get_all_venue_coupons(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning all venue coupons for vendors.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _all_venue_coupons_reading_flow(conn, ctx).resolved(intro)
    return outro.response
