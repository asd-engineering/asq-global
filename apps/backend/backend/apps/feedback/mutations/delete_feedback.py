"""
backend.apps.feedback.mutations.delete_feedback
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.feedback.extractors.extracted_feedback_id import (
    ExtractedFeedbackId,
)
from backend.apps.feedback.signals.listed import Listed
from backend.apps.feedback.stores.deleted_feedback import DeletedFeedback
from backend.apps.image.stores.deleted_storage_file import DeletedImage
from backend.apps.image.stores.images_storage_service import (
    ImagesStorageService,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def delete_feedback_flow(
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
                'deleted_feedback': DeletedFeedback(request=request),
                'deleted_image': DeletedImage(),
                'extracted_feedback_id': ExtractedFeedbackId(),
                'image_storage_service': ImagesStorageService(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    # delete feedback
                    'deleted_feedback': [
                        'db_connected',
                        'extracted_feedback_id',
                    ],
                    # delete feedback user avatar image from the external storage
                    'deleted_image': [
                        'deleted_feedback',
                        'image_storage_service',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.delete_feedback')
@ChainWrapper
async def delete_feedback(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to delete feedback.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await delete_feedback_flow(conn, ctx).resolved(intro)
    return outro.response
