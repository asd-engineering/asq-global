"""
backend.apps.account.resources.email_verifying
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_token import (
    ExtractedQueryToken,
)
from backend.apps.account.extractors.extracted_token_email import (
    ExtractedTokenEmail,
)
from backend.apps.account.extractors.extracted_websockets import (
    ExtractedWebsockets,
)
from backend.apps.account.signals.email_verified import EmailVerified
from backend.apps.account.stores.verified_email import VerifiedEmail
from backend.apps.account.stores.specific_account import SpecificAccountByEmail
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class EmailVerifying:
    """
    Mixin which adds an action to verify user's e-mail
    """

    @action('account/verify-email/{token}/', 'GET', permissions=AllowAny)
    async def verify_email(self, request: web.Request) -> web.Response:
        """
        Resource for the e-mail verifying
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._email_verifying_flow(connection, request).resolved(intro)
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
    def _email_verifying_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'account': SpecificAccountByEmail(),
                    'db_connected': DBConnector(connection),
                    'extracted_token_email': ExtractedTokenEmail(),
                    'extracted_query_token': ExtractedQueryToken(),
                    'extracted_websockets': ExtractedWebsockets(),
                    'email_verified_signal': EmailVerified(),
                    'verified_email': VerifiedEmail(request=request),
                }
            )
            .with_relations(
                {
                    'email_verified_signal': {
                        'verified_email': [
                            'db_connected',
                            'extracted_websockets',
                            {
                                'account': [
                                    {
                                        'extracted_token_email': 'extracted_query_token'
                                    },
                                    'db_connected',
                                ],
                            },
                            'extracted_token_email',
                        ]
                    }
                }
            )
        )
