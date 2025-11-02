"""
backend.apps.organisation.resources.reading
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.organisation.stores.specific_organisation import (
    SpecificOrganisation,
)
from backend.apps.organisation.signals.read import Read_
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class Reading:
    """
    Mixin which adds an action to read the specific Organisation
    """

    @action(
        'organisation/', 'GET', permissions=IsAuthenticated
    )  # TODO: Add permission for the org owners
    async def read_organisation(self, request: web.Request) -> web.Response:
        """
        Resource for the request user organisation fetching
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: self._reading_flow(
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
    def _reading_flow(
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
                    'organisation': SpecificOrganisation(request=request),
                    'read': Read_(),
                }
            )
            .with_relations({'read': {'organisation': 'db_connected'}})
        )
