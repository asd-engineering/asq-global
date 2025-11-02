"""
backend.apps.space.resolvers.all_collection_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.collection.extractors.extracted_collection_id import (
    ExtractedCollectionId,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.signals.listed import CollectionSpacesListed
from backend.apps.space.stores.spaces import AllCollectionSpaces
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_spaces': AllCollectionSpaces(),
                'db_connected': DBConnector(connection),
                'extracted_collection_id': ExtractedCollectionId(),
                'extracted_pagination': ExtractedPagination(),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': CollectionSpacesListed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_spaces': [
                        'db_connected',
                        'extracted_collection_id',
                        'extracted_pagination',
                        'extracted_venue_id',
                    ]
                },
            }
        )
    )


@Resolver('Query.get_collection_spaces')
@ChainWrapper(read_only=True)
async def resolve_get_collection_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all organisation collection spaces with optional filter by venue ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn).resolved(intro)
    return outro.response
