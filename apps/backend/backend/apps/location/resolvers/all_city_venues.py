"""
backend.apps.location.resolvers.all_city_venues
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.location.extractors.extracted_slug import (
    ExtractedSeoEntitySlug,
)
from backend.apps.location.signals.listed import Listed
from backend.apps.location.stores.all_venues import AllSeoCityVenues
from backend.apps.venue_tag.extractors.extracted_venue_tag import (
    ExtractedVenueTag,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_venues': AllSeoCityVenues(),
                'db_connected': DBConnector(connection),
                'extracted_pagination': ExtractedPagination(),
                'extracted_seo_entity_slug': ExtractedSeoEntitySlug(),
                'extracted_venue_tag': ExtractedVenueTag(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_venues': [
                        'db_connected',
                        'extracted_seo_entity_slug',
                        'extracted_pagination',
                        'extracted_venue_tag',
                    ]
                }
            }
        )
    )


@Resolver('SeoEntity.venues')
@ChainWrapper(read_only=True)
async def resolve_get_all_city_venues(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a list of venues within the SEO city with provided slug.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn, ctx).resolved(intro)
    return outro.response
