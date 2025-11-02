"""
backend.apps.collection_social_media.resolvers.all_collection_social_media
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.collection.extractors.extracted_collection_id import (
    ExtractedCollectionId,
)
from backend.apps.collection_social_media.signals.listed import Listed
from backend.apps.collection_social_media.stores.all_social_media import (
    AllCollectionSocialMedia,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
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
                'all_social_media': AllCollectionSocialMedia(),
                'db_connected': DBConnector(connection),
                'extracted_collection_id': ExtractedCollectionId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_social_media': [
                        'db_connected',
                        'extracted_collection_id',
                    ]
                },
            }
        )
    )


@Resolver('Collection.social_media')
@ChainWrapper(read_only=True)
async def resolve_get_all_collection_social_media(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all organisation collection social media.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing_flow(conn).resolved(intro)
    return outro.response
