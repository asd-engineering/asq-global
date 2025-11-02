"""
backend.apps.venue_tag.resolvers.all_venue_tags
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.venue_tag.signals.listed import Listed
from backend.apps.venue_tag.stores.all_venue_tags import AllVenueTags
from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_venue_tags': AllVenueTags(),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_venue_tags': [
                        'db_connected',
                        'extracted_venue_id',
                    ]
                }
            }
        )
    )


@Resolver('Venue.venue_tags')
@ChainWrapper(read_only=True)
async def resolve_all_venue_tags(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Returning list of the venue tags
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing(conn).resolved(intro)
    return outro.response
