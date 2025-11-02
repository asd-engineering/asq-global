"""
backend.apps.space.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.signals.listed_ import Listed_
from backend.apps.space.stores.spaces import AllVenueSpaces
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all Venue Spaces
    """

    @action(r'venue/{venue_id:\d+}/space/', 'GET', permissions=AllowAny)
    async def list_spaces(self, request: web.Request) -> web.Response:
        """
        Resource for fetching the list of venue spaces
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._spaces_listing_flow(
                connection, request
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
    def _spaces_listing_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'listed': Listed_(),
                    'spaces': AllVenueSpaces(request=request),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'spaces': ['db_connected', 'extracted_venue_id']
                    },
                }
            )
        )
