"""
backend.apps.image.resources.creating
"""

from typing import Type, Union

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.chat.stores.updated_chat_avatar import UpdatedChatAvatar
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.image.extractors.extracted_image_ import ExtractedImage_
from backend.apps.image.extractors.extracted_images_ids_ import (
    ExtractedImagesIds_,
)
from backend.apps.image.extractors.extracted_image_fields import (
    ExtractedImageFields,
)
from backend.apps.image.signals.created import Created
from backend.apps.image.signals.bulk_linked_ import BulkLinked_
from backend.apps.image.stores.bulk_linked_images import BulkLinkedImages
from backend.apps.image.stores.created_image_record import CreatedImageRecord
from backend.apps.image.stores.images_storage_service import (
    ImagesStorageService,
)
from backend.apps.image.stores.uploaded_image import UploadedImage
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space.models import SpaceModel
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue.models import VenueModel
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


MAPPING = {
    VenueModel: {'extractor': ExtractedVenueId_},
    SpaceModel: {'extractor': ExtractedSpaceId_},
}


class Creating:
    """
    Mixin which adds an action to upload and create a new image
    """

    @action('image/', 'POST', permissions=IsAuthenticated)
    async def upload_image(self, request: web.Request) -> web.Response:
        """
        Resource for posting image to ImageKit.io via ASQ Global backend
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._image_uploading_flow(
                connection, request
            ).resolved(intro),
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
    def _image_uploading_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'created': Created(),
                    'created_image_record': CreatedImageRecord(
                        request=request
                    ),
                    'db_connected': DBConnector(connection),
                    'extracted_image': ExtractedImage_(),
                    'extracted_image_fields': ExtractedImageFields(),
                    'images_storage_service': ImagesStorageService(),
                    'updated_chat_avatar': UpdatedChatAvatar(request=request),
                    'uploaded_image': UploadedImage(request=request),
                }
            )
            .with_relations(
                {
                    'created': {
                        'created_image_record': [
                            'db_connected',
                            {
                                'uploaded_image': [
                                    'images_storage_service',
                                    'extracted_image',
                                    'extracted_image_fields',
                                ]
                            },
                        ],
                        'updated_chat_avatar': 'created_image_record',
                    }
                }
            )
        )

    @action(
        r'image/venue/{venue_id:\d+}/bulk/',
        'POST',
        permissions=IsAuthenticated,
    )
    async def bulk_create_venue_images(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for linking images with venue
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_linking_flow(
                connection, entity=VenueModel
            ).resolved(intro),
            request.app['pool'],
        )

        if outro.is_ready and outro.response is not None:
            return outro.response
        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @action(
        r'image/space/{space_id:\d+}/bulk/',
        'POST',
        permissions=IsAuthenticated,
    )
    async def bulk_create_space_images(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for linking images with space
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_linking_flow(
                connection, entity=SpaceModel
            ).resolved(intro),
            request.app['pool'],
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
    def _bulk_linking_flow(
        connection: PoolConnectionProxy,
        entity: Union[Type[VenueModel], Type[SpaceModel]],
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_linked_images': BulkLinkedImages(),
                    'db_connected': DBConnector(connection),
                    'extracted_entity_id': MAPPING.get(entity).get(
                        'extractor'
                    )(),
                    'extracted_images_ids': ExtractedImagesIds_(),
                    'linked': BulkLinked_(),
                }
            )
            .with_relations(
                {
                    'linked': {
                        # connect previously uploaded images to the space or venue
                        'bulk_linked_images': [
                            'extracted_images_ids',
                            'db_connected',
                            'extracted_entity_id',
                        ]
                    }
                }
            )
        )
