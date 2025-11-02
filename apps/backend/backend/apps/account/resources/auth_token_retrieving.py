"""
backend.apps.account.resources.auth_token_retrieving
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_login import ExtractedLogin
from backend.apps.account.signals.auth_token_retrieved import (
    AuthTokenRetrieved,
)
from backend.apps.account.stores.auth_token import AuthToken
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.permissions import Not
from backend.utils.views import action


class AuthTokenRetrieving:
    """
    Mixin which adds an action to retrieve the auth token
    """

    @action('account/auth-token/', 'POST', permissions=Not(IsAuthenticated))
    async def retrieve_auth_token(self, request: web.Request) -> web.Response:
        """
        Resource for the auth token retrieving
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._auth_token_retrieving_flow(connection, request).resolved(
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
    def _auth_token_retrieving_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'auth_token': AuthToken(request=request),
                    'db_connected': DBConnector(connection),
                    'extracted_login': ExtractedLogin(),
                    'read': AuthTokenRetrieved(),
                }
            )
            .with_relations(
                {
                    'read': [
                        {
                            'auth_token': [
                                'db_connected',
                                'extracted_login',
                            ]
                        },
                    ]
                }
            )
        )
