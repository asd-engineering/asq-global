"""
backend.apps.venue.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue.signals.read_ import Read_
from backend.apps.venue.stores.specific_venue import SpecificVenueById
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import (
    HideVenueWhenUnpublished,
    And,
    IsVenueOwner,
)
from backend.utils.views import action


class Reading:
    """
    Mixin which adds an action to read the specific venue
    """

    @action(
        r'venue/{venue_id:\d+}/',
        'GET',
        permissions=And(IsVenueOwner, HideVenueWhenUnpublished),
    )
    async def read_venue(self, request: web.Request) -> web.Response:
        """
        Resource for venue by ID fetching
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._reading_flow(connection).resolved(intro),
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
    def _reading_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'extracted_venue_id': ExtractedVenueId_(),
                    'read': Read_(),
                    'specific_venue': SpecificVenueById(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'specific_venue': [
                            'db_connected',
                            'extracted_venue_id',
                        ]
                    }
                }
            )
        )
