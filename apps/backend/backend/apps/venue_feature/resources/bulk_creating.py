"""
backend.apps.venue_feature.resources.bulk_creating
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
from backend.apps.feature.validators.valid_feature_ids import ValidFeatureIds
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue_feature.signals.bulk_created import BulkCreated
from backend.apps.venue_feature.stores.bulk_created_venue_features import (
    BulkCreatedVenueFeatures,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.views import action
from backend.utils.permissions import IsAuthenticated


class BulkCreating:
    """
    Mixin which adds an action to create a new list of Venue Features
    """

    @action('venue/feature/bulk/', 'POST', permissions=IsAuthenticated)
    async def create_venue_features(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for venue features bulk adding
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
                    'bulk_created': BulkCreated(),
                    'bulk_created_venue_features': BulkCreatedVenueFeatures(),
                    'db_connected': DBConnector(connection),
                    'extracted_feature_ids': ExtractedFeatureIds_(),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'valid_feature_ids': ValidFeatureIds(),
                }
            )
            .with_relations(
                {
                    'bulk_created': {
                        'bulk_created_venue_features': [
                            'db_connected',
                            'extracted_venue_id',
                            {'valid_feature_ids': 'extracted_feature_ids'},
                        ]
                    }
                }
            )
        )
