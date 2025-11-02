"""
backend.apps.space_service.resources.bulk_creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_service.extractors.extracted_space_services_ import (
    ExtractedSpaceServices_,
)
from backend.apps.space_service.signals.bulk_created_ import BulkCreated_
from backend.apps.space_service.stores.bulk_created_space_services_ import (
    BulkCreatedSpaceServices_,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsSpaceOwner
from backend.utils.views import action


class BulkCreating:
    """
    Mixin which adds an action to create new venue services in bulk
    """

    @action('space/facility/bulk/', 'POST', permissions=IsSpaceOwner)
    async def bulk_create_space_facilities(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space services bulk adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._space_facilities_bulk_creating_flow(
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
    def _space_facilities_bulk_creating_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_created_space_services': BulkCreatedSpaceServices_(),
                    'bulk_created': BulkCreated_(),
                    'db_connected': DBConnector(connection),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'extracted_space_services': ExtractedSpaceServices_(),
                }
            )
            .with_relations(
                {
                    'bulk_created': {
                        'bulk_created_space_services': [
                            'db_connected',
                            'extracted_space_services',
                            'extracted_space_id',
                        ]
                    },
                }
            )
        )
