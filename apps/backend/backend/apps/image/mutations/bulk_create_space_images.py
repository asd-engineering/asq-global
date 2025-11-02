"""
backend.apps.image.mutations.bulk_create_space_images
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.image.extractors.extracted_images_ids import (
    ExtractedImagesIds,
)
from backend.apps.image.signals.bulk_linked import BulkLinked
from backend.apps.image.stores.bulk_linked_space_images import (
    BulkLinkedSpaceImages,
)
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def bulk_linking_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'bulk_linked': BulkLinked(),
                'bulk_linked_space_images': BulkLinkedSpaceImages(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_images_ids': ExtractedImagesIds(),
            }
        )
        .with_relations(
            {
                'bulk_linked': {
                    'bulk_linked_space_images': [
                        'db_connected',
                        'extracted_space_id',
                        'extracted_images_ids',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.bulk_create_space_images')
@ChainWrapper
async def bulk_create_space_images(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of creating new space images.
    """

    space_id = ctx.get('space_id')

    conn = kwargs['conn']
    intro = kwargs['intro']

    intro.context.update({'space_id': space_id})
    outro = await bulk_linking_flow(conn).resolved(intro)
    return outro.response
