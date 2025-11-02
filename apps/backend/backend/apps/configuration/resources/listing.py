"""
backend.apps.configuration.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.configuration.signals.listed import Listed
from backend.apps.configuration.stores.all_configurations import (
    AllConfigurations,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all configurations
    """

    @action('configuration/', 'GET', permissions=AllowAny)
    async def list_configurations(self, request: web.Request) -> web.Response:
        """
        Resource for available configurations listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            func=lambda connection: self._configurations_listing_flow(
                connection
            ).resolved(intro),
            pool=request.app['pool'],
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
    def _configurations_listing_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'configurations': AllConfigurations(),
                    'db_connected': DBConnector(connection),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'configurations': 'db_connected'}})
        )
