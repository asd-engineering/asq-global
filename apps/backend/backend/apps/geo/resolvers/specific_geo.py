"""
backend.apps.geo.resolvers.specific_geo
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.geo.extractors.extracted_geo_id import ExtractedGeoId
from backend.apps.geo.signals.read import Read
from backend.apps.geo.stores.specific_geo import SpecificGeoById
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def reading_by_id_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_geo_id': ExtractedGeoId(),
                'read': Read(),
                'specific_geo': SpecificGeoById(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_geo': ['extracted_geo_id', 'db_connected'],
                },
            }
        )
    )


@Resolver('Venue.venue_geo')
@ChainWrapper(read_only=True)
async def resolve_venue_geo(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver responsible for fetching the geo details by the ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await reading_by_id_flow(conn).resolved(intro)
    return outro.response
