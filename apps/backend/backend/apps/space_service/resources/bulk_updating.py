"""
backend.apps.space_service.resources.bulk_updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_service.signals.bulk_updated import BulkUpdated
from backend.apps.space_service.stores.bulk_deleted_space_services import (
    BulkDeletedSpaceServices,
)
from backend.apps.space_service.extractors.extracted_space_services_ import (
    ExtractedSpaceServices_,
)
from backend.apps.space_service.stores.bulk_updated_space_services import (
    BulkUpdatedSpaceServices,
)
from backend.apps.space_service.validators.completed_bulk_updated_space_services import (
    CompletedBulkUpdatedSpaceServices,
)
from backend.apps.venue_service.extractors.extracted_venue_services_to_delete_ids import (
    ExtractedVenueServicesToDeleteIds,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsSpaceOwner
from backend.utils.views import action


class BulkUpdating:
    """
    Mixin which adds an action to update space services in bulk
    """

    @action('space/facility/bulk/', 'PATCH', permissions=IsSpaceOwner)
    async def bulk_update_venue_services(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space services bulk updating
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_facilities_bulk_updating_flow(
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
    def _space_facilities_bulk_updating_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_deleted_space_services': BulkDeletedSpaceServices(),
                    'bulk_updated': BulkUpdated(),
                    'bulk_updated_space_services': BulkUpdatedSpaceServices(),
                    'completed_bulk_update': CompletedBulkUpdatedSpaceServices(),
                    'db_connected': DBConnector(connection),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'extracted_space_services': ExtractedSpaceServices_(),
                    'extracted_venue_services_to_delete_ids': ExtractedVenueServicesToDeleteIds(),
                }
            )
            .with_relations(
                {
                    'bulk_updated': {
                        'completed_bulk_update': {
                            'bulk_updated_space_services': [
                                'db_connected',
                                'extracted_space_services',
                                'extracted_space_id',
                            ],
                            'bulk_deleted_space_services': [
                                'db_connected',
                                'extracted_venue_services_to_delete_ids',
                            ],
                        },
                    },
                }
            )
        )
