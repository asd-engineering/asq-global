"""
backend.apps.space.mutations.update_space_seo
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_seo_details import (
    ExtractedSpaceSeoDetails,
)
from backend.apps.space.signals.read import ReadSpaceSeo
from backend.apps.space.stores.updated_space_seo import UpdatedSpaceSeo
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
                'extracted_space_seo_details': ExtractedSpaceSeoDetails(),
                'extracted_locale': ExtractedLocale(),
                'read': ReadSpaceSeo(),
                'updated_space_seo': UpdatedSpaceSeo(),
            }
        )
        .with_relations(
            {
                'read': {
                    'updated_space_seo': [
                        'db_connected',
                        'extracted_space_seo_details',
                        'extracted_locale',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.update_space_seo')
@ChainWrapper
async def update_space_seo(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for updating space SEO (admins only)
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _updating_flow(conn).resolved(intro)
    return outro.response
