"""
backend.apps.image.resources.updating
"""

from typing import Type, Union

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.image.extractors.extracted_images_to_delete_ids import (
    ExtractedImagesToDeleteIds,
)

from backend.apps.image.extractors.extracted_images_to_update_ids import (
    ExtractedImagesToUpdateIds,
)
from backend.apps.image.signals.bulk_updated import BulkUpdated
from backend.apps.image.stores.bulk_deleted_all_images import (
    BulkDeletedAllImages,
)
from backend.apps.image.stores.bulk_linked_images import (
    ConnectedUploadedImages,
)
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


class Updating:
    """
    Mixin which adds an action to remove venue or space images in bulk
    """

    @action(
        r'image/venue/{venue_id:\d+}/bulk/',
        'PATCH',
        permissions=IsAuthenticated,
    )
    async def bulk_update_venue_images(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for updating venue images
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_updating_flow(
                connection, entity=VenueModel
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

    @action(
        r'image/space/{space_id:\d+}/bulk/',
        'PATCH',
        permissions=IsAuthenticated,
    )
    async def bulk_update_space_images(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for updating space images
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_updating_flow(
                connection, entity=SpaceModel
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
    def _bulk_updating_flow(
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
                    'bulk_deleted_images': BulkDeletedAllImages(),
                    'connected_uploaded_images': ConnectedUploadedImages(),
                    'db_connected': DBConnector(connection),
                    'extracted_entity_id': MAPPING.get(entity).get(
                        'extractor'
                    )(),
                    'extracted_images_ids': ExtractedImagesToUpdateIds(),
                    'extracted_images_to_delete_ids': ExtractedImagesToDeleteIds(),
                    'updated': BulkUpdated(),
                }
            )
            .with_relations(
                {
                    'updated': {
                        # connect previously uploaded images to a space or venue
                        'connected_uploaded_images': [
                            'extracted_images_ids',
                            'db_connected',
                            'extracted_entity_id',
                        ],
                        # delete image records that were removed from a space or venue
                        'bulk_deleted_images': [
                            'db_connected',
                            'extracted_images_to_delete_ids',
                            'extracted_entity_id',
                        ],
                    }
                }
            )
        )
