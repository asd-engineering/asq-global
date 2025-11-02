"""
backend.apps.collection.mutations.update_collection
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.collection.extractors.extracted_collection_fields import (
    ExtractedCollectionFields,
)
from backend.apps.collection.signals.updated import Updated
from backend.apps.collection.stores.updated_collection import UpdatedCollection
from backend.apps.collection_social_media.stores.deleted_social_media import (
    DeletedSocialMedia,
)
from backend.apps.collection_social_media.stores.updated_social_media import (
    UpdatedSocialMedia,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _updating_flow(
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
                'deleted_social_media': DeletedSocialMedia(),
                'extracted_collection_fields': ExtractedCollectionFields(),
                'updated_collection': UpdatedCollection(request=request),
                'updated_social_media': UpdatedSocialMedia(),
                'updated': Updated(),
            }
        )
        .with_relations(
            {
                'updated': {
                    'updated_collection': [
                        'db_connected',
                        'extracted_collection_fields',
                    ],
                    'updated_social_media': [
                        'db_connected',
                        'extracted_collection_fields',
                        'updated_collection',
                    ],
                    'deleted_social_media': [
                        'db_connected',
                        'extracted_collection_fields',
                        'updated_collection',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.update_collection')
@ChainWrapper
async def update_collection(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of updating collection details.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _updating_flow(conn, ctx).resolved(intro)
    return outro.response
