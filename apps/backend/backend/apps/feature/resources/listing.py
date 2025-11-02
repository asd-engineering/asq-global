"""
backend.apps.feature.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.feature.stores.all_features import AllGlobalFeatures
from backend.apps.feature.stores.all_features import AllSpaceFeatures
from backend.apps.feature.stores.all_features import AllVenueFeatures
from backend.apps.feature.signals.listed import Listed
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.views import action
from backend.utils.permissions import AllowAny


class Listing:
    """
    Mixin which adds an action to list all general features
    """

    @action('feature/global/', 'GET', permissions=AllowAny)
    async def list_global_features(self, request: web.Request) -> web.Response:
        """
        Resource for available features listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._global_listing_flow(connection).resolved(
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
    def _global_listing_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'features': AllGlobalFeatures(),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'features': 'db_connected'}})
        )

    @action('feature/space/', 'GET', permissions=AllowAny)
    async def list_space_features(self, request: web.Request) -> web.Response:
        """
        Resource for available space features listing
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
                    'features': AllSpaceFeatures(),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'features': 'db_connected'}})
        )

    @action('feature/venue/', 'GET', permissions=AllowAny)
    async def list_venue_features(self, request: web.Request) -> web.Response:
        """
        Resource for available venue features listing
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
                    'features': AllVenueFeatures(),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'features': 'db_connected'}})
        )
