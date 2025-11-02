"""
backend.apps.location.mutations.update_city_seo
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.location.extractors.extracted_city_seo_details import (
    ExtractedCitySeoDetails,
)
from backend.apps.location.signals.read import ReadLocationSeo
from backend.apps.location.stores.updated_city_seo import UpdatedCitySeo
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _updating_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Updating flow
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_city_seo_details': ExtractedCitySeoDetails(),
                'extracted_locale': ExtractedLocale(),
                'read': ReadLocationSeo(),
                'updated_city_seo': UpdatedCitySeo(),
            }
        )
        .with_relations(
            {
                'read': {
                    'updated_city_seo': [
                        'db_connected',
                        'extracted_city_seo_details',
                        'extracted_locale',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.update_city_seo')
@ChainWrapper
async def update_city_seo(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for updating city SEO (admins only)
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _updating_flow(conn).resolved(intro)
    return outro.response
