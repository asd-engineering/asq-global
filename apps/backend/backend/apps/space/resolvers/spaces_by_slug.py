"""
backend.apps.space.resolvers.spaces_by_slug
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.extractors.extracted_space_slugs import (
    ExtractedSpaceSlugs,
)
from backend.apps.space.signals.listed import Listed
from backend.apps.space.stores.spaces import SpacesBySlug
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_space_slugs': ExtractedSpaceSlugs(),
                'listed': Listed(),
                'spaces_by_slug': SpacesBySlug(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'spaces_by_slug': [
                        'db_connected',
                        'extracted_space_slugs',
                    ]
                },
            }
        )
    )


@Resolver('Query.get_spaces_by_slug')
@ChainWrapper(read_only=True)
async def get_spaces_by_slug(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning information for the space carousel on a home page (CMS block)
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn).resolved(intro)
    return outro.response
