"""
backend.apps.venue_feature.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.venue.extractors.extracted_venue_id_ import ExtractedVenueId_
from backend.apps.venue_feature.signals.listed_ import Listed_
from backend.apps.venue_feature.stores.all_venue_features import (
    AllVenueFeatures,
)
from backend.reflowmode.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsVenueOwner
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all Venue Features
    """

    @action(r'venue/{venue_id:\d+}/feature/', 'GET', permissions=IsVenueOwner)
    async def list_venue_features(self, request: web.Request) -> web.Response:
        """
        Resource for venue features listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._listing_flow(connection).resolved(intro),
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
    def _listing_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return Reflow().with_components(
            [
                AllVenueFeatures(),
                DBConnector(connection),
                ExtractedVenueId_(),
                Listed_(),
            ]
        )
