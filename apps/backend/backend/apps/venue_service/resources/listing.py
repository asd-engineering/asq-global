"""
backend.apps.venue_service.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue_service.signals.listed_ import Listed_
from backend.apps.venue_service.stores.all_venue_services import (
    AllVenueServices,
)
from backend.reflow import Reflow
from backend.utils import exceptions

from backend.utils.permissions import IsVenueOwner
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list Venue Services
    """

    @action(r'venue/{venue_id:\d+}/services/', 'GET', permissions=IsVenueOwner)
    async def list_venue_services(self, request: web.Request) -> web.Response:
        """
        Resource for venue services listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._venue_services_listing_flow(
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
    def _venue_services_listing_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'all_venue_services': AllVenueServices(),
                    'db_connected': DBConnector(connection),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'listed': Listed_(),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'all_venue_services': [
                            'db_connected',
                            'extracted_venue_id',
                        ],
                    }
                }
            )
        )
