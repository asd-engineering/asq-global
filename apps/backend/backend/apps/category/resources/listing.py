"""
backend.apps.category.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.category.signals.listed import Listed
from backend.apps.category.stores.all_categories import AllCategories
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class Listing:
    """
    Mixin which adds an action to list all category
    """

    @action('category/', 'GET', permissions=AllowAny)
    async def list_categories(self, request: web.Request) -> web.Response:
        """
        Resource for available categories listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._categories_listing_flow(
                request, connection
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
    def _categories_listing_flow(
        request: web.Request, connection: PoolConnectionProxy
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'categories': AllCategories(request=request),
                    'db_connected': DBConnector(connection),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'categories': 'db_connected'}})
        )
