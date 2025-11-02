"""
backend.apps.venue_tag.mutations.add_venue_tags
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.tag.extractors.extracted_tag_ids import ExtractedTagIds
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.apps.venue_tag.signals.listed import Listed
from backend.apps.venue_tag.stores.added_venue_tags import AddedVenueTags
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def add_venue_tags_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'added_venue_tags': AddedVenueTags(),
                'db_connected': DBConnector(connection),
                'extracted_tags_ids': ExtractedTagIds(),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'added_venue_tags': [
                        'db_connected',
                        'extracted_venue_id',
                        'extracted_tags_ids',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.add_venue_tags')
@ChainWrapper
async def add_venue_tags(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to add new venue tag.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await add_venue_tags_flow(conn).resolved(intro)
    return outro.response
