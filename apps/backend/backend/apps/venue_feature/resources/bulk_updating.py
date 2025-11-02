"""
backend.apps.venue_feature.resources.bulk_updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.feature.extractors.extracted_feature_ids_to_delete import (
    ExtractedFeatureIdsToDelete,
)
from backend.apps.feature.validators.valid_feature_ids_to_delete import (
    ValidFeatureIdsToDelete,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue_feature.signals.bulk_updated import BulkUpdated
from backend.apps.venue_feature.stores.bulk_deleted_venue_features import (
    BulkDeletedVenueFeatures,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsVenueOwner
from backend.utils.views import action


class BulkUpdating:
    """
    Mixin which adds an action to delete (unlink) Venue Features
    """

    @action('venue/feature/bulk/', 'PATCH', permissions=IsVenueOwner)
    async def update_venue_features(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for venue features bulk deleting
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._bulk_updating_flow(connection).resolved(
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
    def _bulk_updating_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'bulk_deleted_venue_features': BulkDeletedVenueFeatures(),
                    'bulk_updated': BulkUpdated(),
                    'db_connected': DBConnector(connection),
                    'extracted_feature_ids_to_delete': ExtractedFeatureIdsToDelete(),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'valid_feature_ids_to_delete': ValidFeatureIdsToDelete(),
                }
            )
            .with_relations(
                {
                    'bulk_updated': {
                        'bulk_deleted_venue_features': [
                            'db_connected',
                            'extracted_venue_id',
                            {
                                'valid_feature_ids_to_delete': 'extracted_feature_ids_to_delete',
                            },
                        ]
                    }
                }
            )
        )
