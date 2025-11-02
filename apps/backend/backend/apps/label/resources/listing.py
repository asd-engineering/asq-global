"""
backend.apps.label.resources.listing
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.label.signals.listed import Listed
from backend.apps.label.stores.all_labels import AllLabels
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.views import action
from backend.utils.permissions import AllowAny


class Listing:
    """
    Mixin which adds an action to list all labels
    """

    @action('label/', 'GET', permissions=AllowAny)
    async def list_labels(self, request: web.Request) -> web.Response:
        """
        Resource for available labels listing
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._labels_listing_flow(connection).resolved(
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
    def _labels_listing_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'db_connected': DBConnector(connection),
                    'labels': AllLabels(),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'labels': 'db_connected'}})
        )
