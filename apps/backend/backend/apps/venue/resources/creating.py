"""
backend.apps.venue.resources.creating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.geo.extractors.extracted_google_session_token import (
    ExtractedGoogleSessionToken_,
)
from backend.apps.geo.extractors.extracted_places_ids import ExtractedPlacesIds
from backend.apps.geo.stores.fetched_places_info import FetchedPlacesInfo
from backend.apps.geo.stores.saved_place import SavedPlace
from backend.apps.venue.extractors.extracted_venue_fields import (
    ExtractedVenueCreationFields,
)
from backend.apps.venue.signals.created import Created
from backend.apps.venue.stores.created_venue import CreatedVenue
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Creating:
    """
    Mixin which adds an action to create a new venue
    """

    @action('venue/', 'POST', permissions=IsAuthenticated)
    async def create_venue(self, request: web.Request) -> web.Response:
        """
        Resource for a new venue adding
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._creating_flow(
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
    def _creating_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'created': Created(),
                    'created_venue': CreatedVenue(request=request),
                    'db_connected': DBConnector(connection),
                    'extracted_google_session_token': ExtractedGoogleSessionToken_(),
                    'extracted_places_ids': ExtractedPlacesIds(),
                    'extracted_venue_creation_fields': ExtractedVenueCreationFields(),
                    'fetched_places_info': FetchedPlacesInfo(request=request),
                    'saved_place': SavedPlace(),
                }
            )
            .with_relations(
                {
                    'created': {
                        # create venue
                        'created_venue': [
                            'db_connected',
                            'extracted_venue_creation_fields',
                            {
                                'saved_place': [
                                    'db_connected',
                                    {
                                        'fetched_places_info': [
                                            'extracted_places_ids',
                                            'extracted_google_session_token',
                                        ],
                                    },
                                ],
                            },
                        ],
                        # push analytics data
                        'analytics_webhook': 'created_venue',
                    },
                }
            )
        )
