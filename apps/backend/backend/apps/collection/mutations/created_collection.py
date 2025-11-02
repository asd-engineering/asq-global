"""
backend.apps.collection.mutations.created_collection
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.collection.extractors.extracted_collection_fields import (
    ExtractedCollectionFields,
)
from backend.apps.collection.signals.created import Created
from backend.apps.collection.stores.created_collection import CreatedCollection
from backend.apps.collection_social_media.stores.created_social_media import (
    CreatedSocialMedia,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.image.extractors.extracted_images_ids import (
    ExtractedImagesIds,
)
from backend.apps.image.stores.bulk_linked_images import BulkLinkedImages
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _creation_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'bulk_linked_images': BulkLinkedImages(),
                'created': Created(),
                'created_collection': CreatedCollection(request=request),
                'created_social_media': CreatedSocialMedia(),
                'db_connected': DBConnector(connection),
                'extracted_collection_fields': ExtractedCollectionFields(),
                'extracted_image_ids': ExtractedImagesIds(),
            }
        )
        .with_relations(
            {
                'created': {
                    'created_collection': [
                        'db_connected',
                        'extracted_collection_fields',
                    ],
                    'created_social_media': [
                        'db_connected',
                        'extracted_collection_fields',
                        'created_collection',
                    ],
                    'bulk_linked_images': [
                        'db_connected',
                        'extracted_image_ids',
                        'created_collection',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.create_collection')
@ChainWrapper
async def create_collection(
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

    outro = await _creation_flow(conn, ctx).resolved(intro)
    return outro.response
