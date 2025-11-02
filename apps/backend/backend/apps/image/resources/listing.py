"""
backend.apps.image.resources.listing
"""

from typing import Type, Union

from aiohttp import web

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.image.signals.listed_ import Listed_
from backend.apps.image.stores.all_images import AllImages
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space.models import SpaceModel
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue.models import VenueModel
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


MAPPING = {
    VenueModel: {'extractor': ExtractedVenueId_},
    SpaceModel: {'extractor': ExtractedSpaceId_},
}


class Listing:
    """
    Mixin which adds an action to list all venue or space images
    """

    @action(r'image/venue/{venue_id:\d+}/', 'GET', permissions=AllowAny)
    async def list_venue_images(self, request: web.Request) -> web.Response:
        """
        Resource for fetching venue images by venue ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._listing_flow(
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

    @action(r'image/space/{space_id:\d+}/', 'GET', permissions=AllowAny)
    async def list_space_images(self, request: web.Request) -> web.Response:
        """
        Resource for fetching space images by space ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._listing_flow(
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
    def _listing_flow(
        connection, entity: Union[Type[VenueModel], Type[SpaceModel]]
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_entity_id': MAPPING.get(entity).get(
                        'extractor'
                    )(),
                    'images': AllImages(),
                    'listed': Listed_(),
                }
            )
            .with_relations(
                {'listed': {'images': ['db_connected', 'extracted_entity_id']}}
            )
        )
