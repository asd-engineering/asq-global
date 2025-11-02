"""
backend.apps.location.resolvers.specific_location_seo
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.location.extractors.extracted_location_id import (
    ExtractedLocationId,
)
from backend.apps.location.signals.read import ReadLocationSeo
from backend.apps.location.stores.specific_location_seo import (
    SpecificLocationSeo,
)
from backend.apps.location.types import LocationType
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _location_seo_reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'extracted_location_id': ExtractedLocationId(),
                'specific_location_seo': SpecificLocationSeo(),
                'read': ReadLocationSeo(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_location_seo': [
                        'db_connected',
                        'extracted_location_id',
                        'extracted_locale',
                    ]
                }
            }
        )
    )


@Resolver('SeoEntity.seo')
@ChainWrapper(read_only=True)
async def resolve_get_specific_location_seo(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific location (city/region) SEO information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']
    location_type = intro.request.get('seo_entity_type')

    if location_type == LocationType.REGION.value:
        return None

    outro = await _location_seo_reading_flow(conn).resolved(intro)
    return outro.response
