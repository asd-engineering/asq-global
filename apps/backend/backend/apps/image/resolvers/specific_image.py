"""
backend.apps.image.resolvers.specific_image
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.image.extractors.extracted_image_id import ExtractedImageId
from backend.apps.image.signals.read import Read
from backend.apps.image.stores.specific_image import SpecificImage
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow(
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
                'extracted_image_id': ExtractedImageId(),
                'specific_image': SpecificImage(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_image': [
                        'db_connected',
                        'extracted_image_id',
                    ]
                }
            }
        )
    )


@Resolver('Collection.logo')
@ChainWrapper(read_only=True)
async def resolve_collection_logo(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific collection image.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_flow(conn, ctx).resolved(intro)

    if not outro.response:
        return None

    return outro.response
