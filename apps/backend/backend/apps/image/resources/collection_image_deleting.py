"""
backend.apps.image.resources.collection_image_deleting
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.collection.extractors.extracted_collection_id import (
    ExtractedCollectionId,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.image.signals.deleted_avatar_signal import (
    DeletedAvatarSignal,
)

from backend.apps.image.stores.bulk_deleted_entity_images import (
    BulkDeletedEntityImages,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated, And, IsCollectionOwner
from backend.utils.views import action


class CollectionLogoDeleting:
    """
    Mixin which adds an action to delete the collection logo image.
    """

    @action(
        r'image/organisation/{collection_id:\d+}/',
        'DELETE',
        permissions=And(
            IsAuthenticated, IsCollectionOwner
        ),  # Update permission
    )
    async def delete_collection_image(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for deleting the collection logo.
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._image_deleting_flow(connection).resolved(
                intro
            ),
            request.app['pool'],
            global_transaction=True,
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _image_deleting_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Image deleting flow.
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'deleted': DeletedAvatarSignal(),
                    'deleted_image_records': BulkDeletedEntityImages(),
                    'extracted_collection_id': ExtractedCollectionId(),
                }
            )
            .with_relations(
                {
                    'deleted': {
                        'deleted_image_records': [
                            'db_connected',
                            'extracted_collection_id',
                        ],
                    }
                }
            )
        )
