"""
backend.apps.geo.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.geo.extractors.extracted_geo_id_ import ExtractedGeoId_
from backend.apps.geo.extractors.extracted_places_ids import ExtractedPlacesIds
from backend.apps.geo.signals.read_ import Read_
from backend.apps.geo.stores.specific_geo import SpecificGeoById
from backend.apps.geo.stores.specific_geo import SpecificGeoByPlaceId
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Reading:
    """
    Mixin which adds an action to read the geo information.
    """

    @action(r'{geo_id:\d+}/', 'GET', permissions=AllowAny)
    async def read_geo_by_id(self, request: web.Request) -> web.Response:
        """
        Resource for fetch a geo information by Geo ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._reading_by_id_flow(connection).resolved(
                intro
            ),
            request.app['pool'],
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _reading_by_id_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_geo_id': ExtractedGeoId_(),
                    'geo': SpecificGeoById(),
                    'read': Read_(),
                }
            )
            .with_relations(
                {
                    'read': {'geo': ['extracted_geo_id', 'db_connected']},
                }
            )
        )

    @action('place/{place_id}/', 'GET', permissions=AllowAny)
    async def read_geo_by_place_id(self, request: web.Request) -> web.Response:
        """
        Resource for fetch geo information by Place ID
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._reading_by_place_id_flow(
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
    def _reading_by_place_id_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_places_ids': ExtractedPlacesIds(),
                    'geo': SpecificGeoByPlaceId(),
                    'read': Read_(),
                }
            )
            .with_relations(
                {
                    'read': {'geo': ['extracted_places_ids', 'db_connected']},
                }
            )
        )
