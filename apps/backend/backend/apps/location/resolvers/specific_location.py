"""
backend.apps.location.resolvers.specific_location
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.geo.extractors.extracted_geo_id import ExtractedGeoId
from backend.apps.location.extractors.extracted_slug import (
    ExtractedSeoEntitySlug,
)
from backend.apps.location.signals.read import Read
from backend.apps.location.stores.specific_entity import (
    SpecificSeoEntity,
    SpecificSeoCityByGeoId,
    SpecificSeoRegionByGeoId,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'extracted_seo_entity_slug': ExtractedSeoEntitySlug(),
                'specific_seo_entity': SpecificSeoEntity(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_seo_entity': [
                        'db_connected',
                        'extracted_seo_entity_slug',
                        'extracted_locale',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_specific_location')
@ChainWrapper(read_only=True)
async def resolve_get_specific_location(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a specific location (city/region) information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    # put pagination into the context to share with other resolvers in chain
    ctx['pagination'] = args.get('pagination')

    outro = await _reading_flow(conn).resolved(intro)
    return outro.response


def _city_reading_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_geo_id': ExtractedGeoId(),
                'specific_seo_city': SpecificSeoCityByGeoId(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_seo_city': [
                        'db_connected',
                        'extracted_geo_id',
                    ]
                }
            }
        )
    )


@Resolver('Geo.city')
@ChainWrapper(read_only=True)
async def resolve_get_specific_city_by_geo_id(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a specific city object.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _city_reading_flow(conn, ctx).resolved(intro)
    return outro.response


def _region_reading_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_geo_id': ExtractedGeoId(),
                'specific_seo_region': SpecificSeoRegionByGeoId(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_seo_region': [
                        'db_connected',
                        'extracted_geo_id',
                    ]
                }
            }
        )
    )


@Resolver('Geo.region')
@ChainWrapper(read_only=True)
async def resolve_get_specific_region_by_geo_id(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a specific region object.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _region_reading_flow(conn, ctx).resolved(intro)
    return outro.response
