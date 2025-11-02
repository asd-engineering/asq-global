"""
backend.apps.venue_feature.resolvers.all_venue_features
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.venue_feature.signals.listed import Listed
from backend.apps.venue_feature.stores.all_venue_features import (
    AllVenueFeatures,
)
from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.utils.graphql_request_context import GraphQLRequestContext


def _venue_features_listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_venue_features': AllVenueFeatures(),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_venue_features': [
                        'db_connected',
                        'extracted_venue_id',
                    ]
                }
            }
        )
    )


@Resolver('Venue.venue_features')
@Resolver('Query.venue_features')
@ChainWrapper(read_only=True)
async def resolve_all_venue_features(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Returning list of the venue features
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _venue_features_listing(conn).resolved(intro)
    return outro.response
