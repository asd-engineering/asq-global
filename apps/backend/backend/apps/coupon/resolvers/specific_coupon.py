"""
backend.apps.coupon.resolvers.specific_coupon
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coupon.signals.read import Read
from backend.apps.coupon.stores.specific_coupon import LatestActiveUserCoupon
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _coupon_reading_flow(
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
                'extracted_space_id': ExtractedSpaceId(),
                'read': Read(),
                'specific_coupon': LatestActiveUserCoupon(request=request),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_coupon': [
                        'db_connected',
                        'extracted_space_id',
                    ],
                }
            }
        )
    )


@Resolver('Space.coupon')
@ChainWrapper(read_only=True)
async def resolve_space_active_coupon(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning an information about a coupon applied to a given space or venue.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _coupon_reading_flow(conn, ctx).resolved(intro)
    return outro.response
