"""
backend.apps.account.resources.verification_resending
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId_,
)
from backend.apps.account.extractors.extracted_verification_method import (
    ExtractedVerificationMethod,
)
from backend.apps.account.signals.verification_resent import VerificationResent
from backend.apps.account.stores.resent_verification import ResentVerification
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.views import action


class VerificationResending:
    """
    Mixin which adds an action to resend the verification
    """

    @action('account/resend-verification/', 'POST')
    async def resend_verification(self, request: web.Request) -> web.Response:
        """
        Resource for the verification resending
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._verification_resending_flow(
                    connection, request
                ).resolved(intro)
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
    def _verification_resending_flow(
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
                    'extracted_account_id': ExtractedAccountId_(),
                    'extracted_method': ExtractedVerificationMethod(),
                    'resent_verification': ResentVerification(request=request),
                    'verification_resent': VerificationResent(),
                }
            )
            .with_relations(
                {
                    'verification_resent': {
                        'resent_verification': [
                            'db_connected',
                            'extracted_account_id',
                            'extracted_method',
                        ]
                    }
                }
            )
        )
