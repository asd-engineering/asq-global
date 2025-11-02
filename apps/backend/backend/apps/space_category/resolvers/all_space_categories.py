"""
backend.apps.space_category.resolvers.all_space_categories
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space_category.stores.all_space_categories import (
    AllSpaceCategories,
)
from backend.apps.space_category.signals.listed import Listed
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_space_categories': AllSpaceCategories(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_space_categories': [
                        'db_connected',
                        'extracted_space_id',
                    ]
                }
            }
        )
    )


@Resolver('Space.space_categories')
@ChainWrapper(read_only=True)
async def resolve_all_space_categories(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all space categories.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await listing_flow(conn).resolved(intro)
    return outro.response
