"""
backend.apps.space_feature.resources.bulk_creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.feature.extractors.extracted_feature_ids_ import (
    ExtractedFeatureIds_,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_feature.stores.bulk_created_space_features import (
    BulkCreatedSpaceFeatures,
)
from backend.apps.space_feature.signals.bulk_created_ import BulkCreated_
from backend.utils import exceptions
from backend.reflow import Reflow

from backend.utils.views import action
from backend.utils.permissions import IsSpaceOwner


class BulkCreating:
    """
    Mixin which adds an action to create a new list of Space Features
    """

    @action('space/feature/bulk/', 'POST', permissions=IsSpaceOwner)
    async def create_space_features(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space features bulk adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_creating_flow(connection).resolved(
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
    def _bulk_creating_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'created': BulkCreated_(),
                    'created_space_features': BulkCreatedSpaceFeatures(),
                    'db_connected': DBConnector(connection),
                    'extracted_feature_ids': ExtractedFeatureIds_(),
                    'extracted_space_id': ExtractedSpaceId_(),
                }
            )
            .with_relations(
                {
                    'created': {
                        'created_space_features': [
                            'db_connected',
                            'extracted_feature_ids',
                            'extracted_space_id',
                        ]
                    }
                }
            )
        )
