"""
backend.apps.venue.resources.updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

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
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue.extractors.extracted_venue_fields import (
    ExtractedVenueUpdatingFields,
)
from backend.apps.venue.signals.updated import Updated
from backend.apps.venue.stores.updated_venue import UpdatedVenue
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsVenueOwner
from backend.utils.views import action


class Updating:
    """
    Mixin which adds an action to update the specific venue
    """

    @action(r'venue/{venue_id:\d+}/', 'PATCH', permissions=IsVenueOwner)
    async def update_venue(self, request: web.Request) -> web.Response:
        """
        Resource for the venue updating
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._updating_flow(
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
    def _updating_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_google_session_token': ExtractedGoogleSessionToken_(),
                    'extracted_places_ids': ExtractedPlacesIds(),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'extracted_venue_updating_fields': ExtractedVenueUpdatingFields(),
                    'fetched_places_info': FetchedPlacesInfo(request=request),
                    'saved_place': SavedPlace(),
                    'updated': Updated(),
                    'updated_venue': UpdatedVenue(request=request),
                }
            )
            .with_relations(
                {
                    'updated': {
                        'updated_venue': [
                            'db_connected',
                            'extracted_venue_updating_fields',
                            'extracted_venue_id',
                            {
                                'saved_place': [
                                    'db_connected',
                                    {
                                        'fetched_places_info': [
                                            'extracted_places_ids',
                                            'extracted_google_session_token',
                                        ],
                                    },
                                ]
                            },
                        ]
                    },
                }
            )
        )
