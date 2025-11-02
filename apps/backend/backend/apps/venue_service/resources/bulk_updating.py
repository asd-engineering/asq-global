"""
backend.apps.venue_service.resources.bulk_updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.venue_service.extractors.extracted_venue_services import (
    ExtractedVenueServices,
)
from backend.apps.venue_service.extractors.extracted_venue_services_to_delete_ids import (
    ExtractedVenueServicesToDeleteIds,
)
from backend.apps.venue_service.signals.bulk_updated import BulkUpdated
from backend.apps.venue_service.stores.bulk_updated_venue_services import (
    BulkUpdatedVenueServices,
)
from backend.apps.venue_service.stores.bulk_deleted_venue_services import (
    BulkDeletedVenueServices,
)
from backend.apps.venue_service.validators.completed_bulk_updated_venue_services import (
    CompletedBulkUpdatedVenueServices,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsVenueOwner
from backend.utils.views import action


class BulkUpdating:
    """
    Mixin which adds an action to update venue services in bulk
    """

    @action('venue/services/bulk/', 'PATCH', permissions=IsVenueOwner)
    async def bulk_update_venue_facilities(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for venue services bulk updating
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._venue_services_bulk_updating_flow(
                connection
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
    def _venue_services_bulk_updating_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_deleted_venue_services': BulkDeletedVenueServices(),
                    'bulk_updated': BulkUpdated(),
                    'bulk_updated_venue_services': BulkUpdatedVenueServices(),
                    'completed_bulk_update': CompletedBulkUpdatedVenueServices(),
                    'db_connected': DBConnector(connection),
                    'extracted_venue_services': ExtractedVenueServices(),
                    'extracted_venue_services_to_delete_ids': ExtractedVenueServicesToDeleteIds(),
                }
            )
            .with_relations(
                {
                    'bulk_updated': {
                        'completed_bulk_update': [
                            {
                                # update venue services in bulk
                                'bulk_updated_venue_services': [
                                    'db_connected',
                                    'extracted_venue_services',
                                ],
                                # delete vee services in bulk
                                'bulk_deleted_venue_services': [
                                    'db_connected',
                                    'extracted_venue_services_to_delete_ids',
                                ],
                            },
                        ],
                    }
                }
            )
        )
