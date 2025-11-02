"""
backend.apps.space_service.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_service.signals.listed_ import (
    ListedAllSpaceServices_,
    ListedAvailableSpaceServices,
)
from backend.apps.space_service.stores.all_space_services import (
    AllSpaceServices,
)
from backend.apps.space_service.stores.all_available_space_services import (
    AllAvailableSpaceServices,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny, IsAuthenticated
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list Space Services
    """

    @action(r'space/{space_id:\d+}/facility/', 'GET', permissions=AllowAny)
    async def list_space_facilities(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space services listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_facilities_listing_flow(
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
    def _space_facilities_listing_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    # REST resource is used only for vendor dashboard so the prices must be original
                    'all_space_services': AllSpaceServices(
                        only_advertised_prices=False
                    ),
                    'db_connected': DBConnector(connection),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'listed': ListedAllSpaceServices_(),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'all_space_services': [
                            'db_connected',
                            'extracted_space_id',
                        ]
                    },
                }
            )
        )

    @action(
        r'space/{venue_id:\d+}/services/', 'GET', permissions=IsAuthenticated
    )
    async def list_available_space_services(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for available space services listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._get_available_space_services(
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
    def _get_available_space_services(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'all_available_space_services': AllAvailableSpaceServices(),
                    'db_connected': DBConnector(connection),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'listed': ListedAvailableSpaceServices(),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'all_available_space_services': [
                            'db_connected',
                            'extracted_venue_id',
                        ]
                    },
                }
            )
        )
