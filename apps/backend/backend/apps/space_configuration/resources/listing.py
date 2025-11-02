"""
backend.apps.space_configuration.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.space.extractors.extracted_space_id_ import ExtractedSpaceId_
from backend.apps.space_configuration.signals.listed_ import Listed_
from backend.apps.space_configuration.stores.all_space_configurations import (
    AllSpaceConfigurations,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all Space Configurations
    """

    @action(
        r'space/{space_id:\d+}/configuration/',
        'GET',
        permissions=AllowAny,
    )
    async def list_space_configurations(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for space configurations listing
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

        return (
            Reflow()
            .with_components(
                {
                    'extracted_space_id': ExtractedSpaceId_(),
                    'db_connected': DBConnector(connection),
                    # REST resource is used only for vendor dashboard so the prices must be original
                    'all_space_configurations': AllSpaceConfigurations(
                        only_advertised_prices=False
                    ),
                    'listed': Listed_(),
                }
            )
            .with_relations(
                {
                    'listed': {
                        'all_space_configurations': [
                            'db_connected',
                            'extracted_space_id',
                        ]
                    }
                }
            )
        )
