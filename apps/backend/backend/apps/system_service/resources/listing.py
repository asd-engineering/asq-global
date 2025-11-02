"""
backend.apps.system_service.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.system_service.signals.listed import Listed
from backend.apps.system_service.stores.all_services import (
    AllSpaceServices,
    AllVenueServices,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all system services
    """

    @action('service/venue/', 'GET', permissions=AllowAny)
    async def list_venue_services(self, request: web.Request) -> web.Response:
        """
        Resource for general system services for venue listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._venue_listing_flow(connection).resolved(
                intro
            ),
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
    def _venue_listing_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'all_venue_services': AllVenueServices(),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'all_venue_services': 'db_connected'}})
        )

    @action('service/space/', 'GET', permissions=AllowAny)
    async def list_space_services(self, request: web.Request) -> web.Response:
        """
        Resource for general system services for space listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_listing_flow(connection).resolved(
                intro
            ),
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
    def _space_listing_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'all_space_services': AllSpaceServices(),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'all_space_services': 'db_connected'}})
        )
