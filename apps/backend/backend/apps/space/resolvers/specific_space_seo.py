"""
backend.apps.space.resolvers.specific_space_seo
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.signals.read import ReadSpaceSeo
from backend.apps.space.stores.specific_space_seo import SpecificSpaceSeo
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _space_seo_reading_flow(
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
                'extracted_locale': ExtractedLocale(),
                'extracted_space_id': ExtractedSpaceId(),
                'specific_space_seo': SpecificSpaceSeo(),
                'read': ReadSpaceSeo(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_space_seo': [
                        'db_connected',
                        'extracted_space_id',
                        'extracted_locale',
                    ]
                }
            }
        )
    )


@Resolver('Space.seo')
@ChainWrapper(read_only=True)
async def resolve_get_specific_space_seo(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific space SEO information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _space_seo_reading_flow(conn, ctx).resolved(intro)
    return outro.response
