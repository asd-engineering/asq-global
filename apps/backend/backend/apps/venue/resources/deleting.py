"""
backend.apps.venue.resources.deleting
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue.signals.deleted import Deleted
from backend.apps.venue.stores.deleted_venue import DeletedVenue
from backend.apps.venue.validators.allowed_deleted_venue import (
    AllowedDeletedVenue,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsVenueOwner
from backend.utils.views import action


class Deleting:
    """
    Mixin which adds an action to delete the specific venue
    """

    @action(r'venue/{venue_id:\d+}/', 'DELETE', permissions=IsVenueOwner)
    async def delete_venue(self, request: web.Request) -> web.Response:
        """
        Resource for the venue with specified ID deleting
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._deleting_flow(
                connection, request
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
    def _deleting_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'allowed_deleted_venue': AllowedDeletedVenue(),
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'db_connected': DBConnector(connection),
                    'deleted': Deleted(),
                    'deleted_venue': DeletedVenue(request=request),
                    'extracted_venue_id': ExtractedVenueId_(),
                }
            )
            .with_relations(
                {
                    'deleted': {
                        'deleted_venue': [
                            'db_connected',
                            'extracted_venue_id',
                            {
                                'allowed_deleted_venue': [
                                    'db_connected',
                                    'extracted_venue_id',
                                ]
                            },
                        ],
                        # push analytics data
                        'analytics_webhook': [
                            'deleted_venue',
                        ],
                    },
                }
            )
        )
