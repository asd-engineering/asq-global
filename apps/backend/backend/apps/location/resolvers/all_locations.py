"""
backend.apps.location.resolvers.all_locations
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
from backend.apps.geo.extractors.extracted_location import ExtractedLocation
from backend.apps.location.extractors.extracted_seo_entity_type import (
    ExtractedSeoEntityType,
)
from backend.apps.location.signals.listed import Listed
from backend.apps.location.stores.all_seo_entities import AllSeoEntities
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _locations_listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_seo_entities': AllSeoEntities(),
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'extracted_location': ExtractedLocation(),
                'extracted_pagination': ExtractedPagination(),
                'extracted_seo_entity_type': ExtractedSeoEntityType(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_seo_entities': [
                        'db_connected',
                        'extracted_locale',
                        'extracted_location',
                        'extracted_seo_entity_type',
                        'extracted_pagination',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_all_locations')
@ChainWrapper(read_only=True)
async def resolve_get_all_locations(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all cities or regions.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _locations_listing_flow(conn).resolved(intro)
    return outro.response
