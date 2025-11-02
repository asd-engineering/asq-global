"""
backend.apps.account.resources.account_retrieving
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.account_id_ import AccountId_
from backend.apps.account.signals.read import Read_
from backend.apps.account.stores.specific_account import SpecificAccountById
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class AccountRetrieving:
    """
    Mixin which adds an action to retrieve the account info
    """

    @action('account/', 'GET', permissions=IsAuthenticated)
    async def retrieve_account(self, request: web.Request) -> web.Response:
        """
        Resource for the account info retrieving
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._account_retrieving_flow(connection).resolved(intro)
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
    def _account_retrieving_flow(connection: PoolConnectionProxy) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'account': SpecificAccountById(),
                    'account_id': AccountId_(),
                    'db_connected': DBConnector(connection),
                    'read': Read_(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'account': [
                            'db_connected',
                            'account_id',
                        ]
                    }
                }
            )
        )
