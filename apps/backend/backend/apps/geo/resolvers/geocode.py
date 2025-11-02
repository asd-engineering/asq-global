"""
backend.apps.geo.resolvers.geocode
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.geo.extractors.extracted_address import (
    ExtractedPlacesAddress,
)
from backend.apps.geo.signals.read import ReadGeocode
from backend.apps.geo.stores.fetched_geocode import FetchedGeocode
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_address': ExtractedPlacesAddress(),
                'fetched_geocode': FetchedGeocode(request=request),
                'read_geocode': ReadGeocode(),
            }
        )
        .with_relations(
            {
                'read_geocode': {
                    'fetched_geocode': 'extracted_address',
                },
            }
        )
    )


@Resolver('Query.get_geocode')
@ChainWrapper(read_only=True)
async def resolve_get_geocode(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver responsible for fetching the geocode for the provided address.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_flow(conn, ctx).resolved(intro)
    return outro.response
