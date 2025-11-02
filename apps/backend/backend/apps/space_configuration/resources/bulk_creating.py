"""
backend.apps.space_configuration.resources.bulk_creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.label.extractors.extracted_label_id_ import ExtractedLabelId_
from backend.apps.configuration_label.stores.bulk_created_configuration_labels import (
    BulkCreatedConfigurationLabels,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_configuration.extractors.extracted_space_configuration_fields_ import (
    ExtractedSpaceConfigurationFields_,
)
from backend.apps.space_configuration.signals.bulk_created_ import BulkCreated_
from backend.apps.space_configuration.stores.bulk_created_space_configurations import (
    BulkCreatedSpaceConfigurations,
)
from backend.apps.space_configuration.validators.completed_bulk_created_space_configurations import (
    CompletedBulkCreatedSpaceConfigurations,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsSpaceOwner
from backend.utils.views import action


class BulkCreating:
    """
    Mixin which adds an action to create new Space Configurations in bulk
    """

    @action(
        r'space/{space_id:\d+}/configuration/bulk/',
        'POST',
        permissions=IsSpaceOwner,
    )
    async def bulk_create_space_configurations(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space configurations bulk adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_creating_flow(connection).resolved(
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
    def _bulk_creating_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_created': BulkCreated_(),
                    'bulk_created_configuration_labels': (
                        BulkCreatedConfigurationLabels()
                    ),
                    'bulk_created_space_configurations': (
                        BulkCreatedSpaceConfigurations()
                    ),
                    'completed_space_configurations': (
                        CompletedBulkCreatedSpaceConfigurations()
                    ),
                    'db_connected': DBConnector(connection),
                    'extracted_configurations_fields': (
                        ExtractedSpaceConfigurationFields_()
                    ),
                    'extracted_label_id': ExtractedLabelId_(),
                    'extracted_space_id': ExtractedSpaceId_(),
                }
            )
            .with_relations(
                {
                    'bulk_created': {
                        'completed_space_configurations': {
                            'bulk_created_space_configurations': [
                                'db_connected',
                                'extracted_configurations_fields',
                                'extracted_space_id',
                                {
                                    'extracted_configurations_fields': [
                                        'db_connected',
                                        'extracted_space_id',
                                    ]
                                },
                            ],
                            'bulk_created_configuration_labels': [
                                'db_connected',
                                'bulk_created_space_configurations',
                                'extracted_label_id',
                            ],
                        }
                    }
                }
            )
        )
