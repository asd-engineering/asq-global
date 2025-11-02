"""
backend.apps.venue.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.venue.signals.listed import Listed_
from backend.apps.venue.stores.all_venues import AllAccountVenues
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all venues
    """

    @action('venue/', 'GET', permissions=IsAuthenticated)
    async def list_venues(self, request: web.Request) -> web.Response:
        """
        Resource for the account list of venues fetching
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._listing_flow(
                connection, request
            ).resolved(intro),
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
    def _listing_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'all_account_venues': AllAccountVenues(request=request),
                    'db_connected': DBConnector(connection),
                    'listed': Listed_(),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'all_account_venues': 'db_connected',
                    }
                }
            )
        )
