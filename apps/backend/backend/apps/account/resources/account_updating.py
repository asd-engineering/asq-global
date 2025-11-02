"""
backend.apps.account.resources.account_updating
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.account_id_ import AccountId_
from backend.apps.account.extractors.extracted_account_update_fields import (
    ExtractedAccountUpdateFields,
)
from backend.apps.account.signals.account_updated import AccountUpdated
from backend.apps.account.stores.specific_account import SpecificAccountById
from backend.apps.account.stores.updated_account import UpdatedAccount
from backend.apps.account.validators.valid_account_update_fields import (
    ValidAccountUpdateFields,
)
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.views import action


class AccountUpdating:
    """
    Mixin which adds an action to update the account
    """

    @action('account/', 'PATCH', permissions=IsAuthenticated)
    async def update_account(self, request: web.Request) -> web.Response:
        """
        Resource for the account profile updating
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._account_updating_flow(connection, request).resolved(
                    intro
                )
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
    def _account_updating_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'account': SpecificAccountById(),
                    'db_connected': DBConnector(connection),
                    'extracted_account_id': AccountId_(),
                    'extracted_account_fields': ExtractedAccountUpdateFields(),
                    'updated': AccountUpdated(),
                    'updated_account': UpdatedAccount(request=request),
                    'valid_account_update_fields': ValidAccountUpdateFields(),
                }
            )
            .with_relations(
                {
                    'updated': {
                        'updated_account': [
                            'db_connected',
                            {
                                'valid_account_update_fields': [
                                    'extracted_account_fields',
                                    'db_connected',
                                ],
                                'account': [
                                    'extracted_account_id',
                                    'db_connected',
                                ],
                            },
                        ]
                    }
                }
            )
        )
