"""
backend.apps.admin.resources.account_retrieving
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId_,
)
from backend.apps.account.signals.read import Read_
from backend.apps.admin.stores.specific_account import SpecificAccount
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
    Mixin which adds an action to retrieve account by ID
    """

    # TODO: Add permission for admin usage only
    @action(r'account/{account_id:\d+}/', 'GET', permissions=IsAuthenticated)
    async def retrieve_account(self, request: web.Request) -> web.Response:
        """
        Resource for the account retrieving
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
                    'account': SpecificAccount(),
                    'db_connected': DBConnector(connection),
                    'extracted_account_id': ExtractedAccountId_(),
                    'read': Read_(),
                }
            )
            .with_relations(
                {
                    'read': {
                        'account': [
                            'db_connected',
                            'extracted_account_id',
                        ]
                    }
                }
            )
        )
