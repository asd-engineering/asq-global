"""
backend.apps.image.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.image.extractors.extracted_image_id import ExtractedImageId_
from backend.apps.image.extractors.extracted_image_fields import (
    ExtractedImageFields,
)
from backend.apps.image.extractors.extracted_images_ids_ import (
    ExtractedImagesIds_,
)
from backend.apps.image.signals.listed_ import Listed_
from backend.apps.image.signals.read import Read_
from backend.apps.image.stores.all_storage_images import AllStorageImages
from backend.apps.image.stores.specific_image import SpecificImage
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Reading:
    """
    Mixin which adds actions to get the images with provided IDs
    from ImageKit.io storage both with provided height and width as
    well as get specific image by ID.
    """

    @action('images/', 'POST', permissions=IsAuthenticated)
    async def fetch_images(self, request: web.Request) -> web.Response:
        """
        Resource for fetching images with provided IDs from ImageKit.io with provided height and width
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._resized_image_reading_flow(
                connection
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
    def _resized_image_reading_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_image_fields': ExtractedImageFields(),
                    'extracted_images_ids': ExtractedImagesIds_(),
                    'images': AllStorageImages(),
                    'listed': Listed_(),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'images': [
                            'db_connected',
                            'extracted_images_ids',
                            'extracted_image_fields',
                        ]
                    }
                }
            )
        )

    @action(r'image/{image_id:\d+}/', 'GET', permissions=IsAuthenticated)
    async def get_image(self, request: web.Request) -> web.Response:
        """
        Resource for fetching the specific image by ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._specific_image_reading_flow(
                connection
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
    def _specific_image_reading_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_image_id': ExtractedImageId_(),
                    'read': Read_(),
                    'specific_image': SpecificImage(),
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
