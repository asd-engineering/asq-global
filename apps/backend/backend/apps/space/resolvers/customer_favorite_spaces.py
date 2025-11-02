"""
backend.apps.space.resolvers.customer_favorite_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.account_id import AccountId
from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.signals.listed import Listed
from backend.apps.space.stores.customer_favorite_spaces import (
    CustomerFavoriteSpaces,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _favorite_spaces_listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'account_id': AccountId(),
                'customer_favorite_spaces': CustomerFavoriteSpaces(),
                'db_connected': DBConnector(connection),
                'extracted_pagination': ExtractedPagination(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'customer_favorite_spaces': [
                        'db_connected',
                        'account_id',
                        'extracted_pagination',
                    ]
                }
            }
        )
    )


@Resolver('Query.customer_favorite_spaces')
@ChainWrapper(read_only=True)
async def resolve_customer_favorite_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning favorite spaces information
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _favorite_spaces_listing_flow(conn).resolved(intro)
    return outro.response
