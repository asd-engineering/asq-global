"""
backend.apps.feedback.mutations.add_feedback
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.feedback.extractors.extracted_feedback_fields import (
    ExtractedFeedbackFields,
)
from backend.apps.feedback.signals.read import Read
from backend.apps.feedback.stores.added_feedback import AddedFeedback
from backend.apps.image.extractors.extracted_image import (
    ExtractedFeedbackImage,
)
from backend.apps.image.extractors.extracted_image_fields import (
    ExtractedFeedbackImageType,
)
from backend.apps.image.stores.images_storage_service import (
    ImagesStorageService,
)
from backend.apps.image.stores.uploaded_image import UploadedImage
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def add_feedback_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'added_feedback': AddedFeedback(request=request),
                'db_connected': DBConnector(connection),
                'extracted_feedback_fields': ExtractedFeedbackFields(),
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
                    'added_feedback': [
                        'db_connected',
                        'extracted_feedback_fields',
                        {
                            'uploaded_image': [
                                'image_storage_service',
                                'extracted_image',
                                'extracted_image_type',
                            ]
                        },
                    ]
                }
            }
        )
    )


@Resolver('Mutation.add_feedback')
@ChainWrapper
async def add_feedback(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to add new feedback.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await add_feedback_flow(conn, ctx).resolved(intro)
    return outro.response
