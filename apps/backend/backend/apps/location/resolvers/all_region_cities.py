"""
backend.apps.location.resolvers.all_region_cities
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.location.extractors.extracted_slug import (
    ExtractedSeoEntitySlug,
)
from backend.apps.location.signals.listed import Listed
from backend.apps.location.stores.all_seo_entities import AllSeoRegionCities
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
                'all_cities': AllSeoRegionCities(),
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'extracted_pagination': ExtractedPagination(),
                'extracted_seo_entity_slug': ExtractedSeoEntitySlug(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_cities': [
                        'db_connected',
                        'extracted_locale',
                        'extracted_seo_entity_slug',
                        'extracted_pagination',
                    ]
                }
            }
        )
    )


@Resolver('SeoEntity.cities')
@ChainWrapper(read_only=True)
async def resolve_get_all_region_cities(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a list of cities within the SEO region with provided slug.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn, ctx).resolved(intro)
    return outro.response
