"""
backend.apps.social_media.resolvers.all_social_media
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.social_media.signals.listed import Listed
from backend.apps.social_media.stores.all_social_media import AllSocialMedia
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
                'all_social_media': AllSocialMedia(),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations({'listed': {'all_social_media': 'db_connected'}})
    )


@Resolver('Query.get_all_social_media')
@ChainWrapper(read_only=True)
async def resolve_all_social_media(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all social media objects related to the application label ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn).resolved(intro)
    return outro.response
