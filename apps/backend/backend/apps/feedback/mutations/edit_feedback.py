"""
backend.apps.feedback.mutations.edit_feedback
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.feedback.extractors.extracted_feedback_fields import (
    ExtractedFeedbackUpdateFields,
)
from backend.apps.feedback.extractors.extracted_feedback_id import (
    ExtractedFeedbackId,
)
from backend.apps.feedback.signals.read import Read
from backend.apps.feedback.stores.edited_feedback import EditedFeedback
from backend.apps.image.extractors.extracted_image import (
    ExtractedFeedbackImage,
)
from backend.apps.image.extractors.extracted_image_fields import (
    ExtractedFeedbackImageType,
)
from backend.apps.image.stores.deleted_storage_file import DeletedImage
from backend.apps.image.stores.images_storage_service import (
    ImagesStorageService,
)
from backend.apps.image.stores.uploaded_image import UploadedImage
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def edit_feedback_flow(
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
                'deleted_image': DeletedImage(),
                'edited_feedback': EditedFeedback(request=request),
                'extracted_feedback_update_fields': ExtractedFeedbackUpdateFields(),
                'extracted_feedback_id': ExtractedFeedbackId(),
                'extracted_image': ExtractedFeedbackImage(),
                'extracted_image_type': ExtractedFeedbackImageType(),
                'image_storage_service': ImagesStorageService(),
                'read': Read(),
                'uploaded_image': UploadedImage(request=request),
            }
        )
        .with_relations(
            {
                'read': {
                    # edit feedback
                    'edited_feedback': [
                        'db_connected',
                        'extracted_feedback_update_fields',
                        'extracted_feedback_id',
                        {
                            'uploaded_image': [
                                'image_storage_service',
                                'extracted_image',
                                'extracted_image_type',
                            ]
                        },
                    ],
                    # delete feedback user avatar image from the external storage if changed
                    'deleted_image': [
                        'edited_feedback',
                        'image_storage_service',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.edit_feedback')
@ChainWrapper
async def edit_feedback(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to edit a feedback.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await edit_feedback_flow(conn, ctx).resolved(intro)
    return outro.response
