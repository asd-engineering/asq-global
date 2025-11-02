"""
backend.apps.space_configuration.resources.bulk_updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.configuration.extractors.extracted_configuration_ids_to_delete import (
    ExtractedConfigurationIdsToDelete,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_configuration.extractors.extracted_space_configuration_fields_ import (
    ExtractedSpaceConfigurationFields_,
)
from backend.apps.space_configuration.signals.bulk_updated import BulkUpdated
from backend.apps.space_configuration.stores.bulk_deleted_space_configurations import (
    BulkDeletedSpaceConfigurations,
)
from backend.apps.space_configuration.stores.bulk_updated_space_configurations import (
    BulkUpdatedSpaceConfigurations,
)
from backend.apps.space_configuration.validators.completed_bulk_updated_space_configurations import (
    CompletedBulkUpdatedSpaceConfigurations,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsSpaceOwner
from backend.utils.views import action


class BulkUpdating:
    """
    Mixin which adds an action to update Space Configurations in bulk
    """

    @action(
        r'space/{space_id:\d+}/configuration/bulk/',
        'PATCH',
        permissions=IsSpaceOwner,
    )
    async def bulk_update_space_configurations(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space configurations updating
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_updating_flow(connection).resolved(
                intro
            ),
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
    def _bulk_updating_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_space_id': ExtractedSpaceId_(),
                    'extracted_configuration_ids_to_delete': (
                        ExtractedConfigurationIdsToDelete()
                    ),
                    'extracted_space_configurations_fields': (
                        ExtractedSpaceConfigurationFields_()
                    ),
                    'bulk_updated_space_configurations': (
                        BulkUpdatedSpaceConfigurations()
                    ),
                    'bulk_deleted_space_configurations': (
                        BulkDeletedSpaceConfigurations()
                    ),
                    'completed_bulk_updated_space_configurations': (
                        CompletedBulkUpdatedSpaceConfigurations()
                    ),
                    'bulk_updated': BulkUpdated(),
                }
            )
            .with_relations(
                {
                    'bulk_updated': {
                        'completed_bulk_updated_space_configurations': {
                            'bulk_updated_space_configurations': [
                                'db_connected',
                                'extracted_space_configurations_fields',
                                'extracted_space_id',
                                {
                                    'extracted_space_configurations_fields': [
                                        'db_connected',
                                        'extracted_space_id',
                                    ]
                                },
                            ],
                            'bulk_deleted_space_configurations': [
                                'db_connected',
                                'extracted_space_id',
                                'extracted_configuration_ids_to_delete',
                            ],
                        }
                    }
                }
            )
        )
