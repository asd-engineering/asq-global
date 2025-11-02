"""
backend.apps.venue_service.resources.bulk_creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space_service.stores.bulk_created_space_services import (
    VenueServicesToAllSpacesActivator,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue_service.extractors.extracted_venue_services import (
    ExtractedVenueServices,
)
from backend.apps.venue_service.signals.bulk_created import BulkCreated
from backend.apps.venue_service.stores.bulk_created_venue_services import (
    BulkCreatedVenueServices,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class BulkCreating:
    """
    Mixin which adds an action to create new venue services in bulk
    """

    @action('venue/services/bulk/', 'POST', permissions=IsAuthenticated)
    async def bulk_create_venue_caterings(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for venue services bulk adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._venue_services_bulk_creation_flow(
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
    def _venue_services_bulk_creation_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_created': BulkCreated(),
                    'bulk_created_venue_services': BulkCreatedVenueServices(),
                    'db_connected': DBConnector(connection),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'extracted_venue_services': ExtractedVenueServices(),
                    'space_services_activator': VenueServicesToAllSpacesActivator(),
                }
            )
            .with_relations(
                {
                    'bulk_created': {
                        # create venue services
                        'bulk_created_venue_services': [
                            'db_connected',
                            'extracted_venue_services',
                            'extracted_venue_id',
                        ],
                        # add created venue services to all the venue spaces
                        'space_services_activator': [
                            'bulk_created_venue_services',
                            'db_connected',
                        ],
                    }
                }
            )
        )
