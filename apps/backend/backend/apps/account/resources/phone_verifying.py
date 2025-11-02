"""
backend.apps.account.resources.phone_verifying
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_phone_code import (
    ExtractedPhoneCode,
)
from backend.apps.account.extractors.extracted_token import (
    ExtractedQueryToken,
)
from backend.apps.account.extractors.extracted_token_phone import (
    ExtractedTokenPhone,
)
from backend.apps.account.extractors.extracted_websockets import (
    ExtractedWebsockets,
)
from backend.apps.account.signals.phone_verified import PhoneVerified
from backend.apps.account.stores.verified_phone import VerifiedPhone
from backend.apps.account.stores.verified_phone_with_link import (
    VerifiedPhoneWithLink,
)
from backend.apps.base.protocols import IntroProtocol
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class PhoneVerifying:
    """
    Mixin which adds an action to verify user's phone
    """

    @action('account/verify-phone/{code}/', 'GET', permissions=AllowAny)
    async def verify_phone(self, request: web.Request) -> web.Response:
        """
        Resource for the phone verifying
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._phone_verifying_flow(connection, request).resolved(intro)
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
    def _phone_verifying_flow(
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
                    'extracted_phone_code': ExtractedPhoneCode(),
                    'verified': PhoneVerified(),
                    'verified_phone': VerifiedPhone(request=request),
                }
            )
            .with_relations(
                {
                    'verified': {
                        'verified_phone': [
                            'db_connected',
                            'extracted_phone_code',
                        ]
                    }
                }
            )
        )

    @action(
        'account/verify-phone-with-link/{token}/', 'GET', permissions=AllowAny
    )
    async def verify_phone_with_link(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for the phone verifying with a link
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._phone_verifying_with_link_flow(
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
    def _phone_verifying_with_link_flow(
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
                    'extracted_token_phone': ExtractedTokenPhone(),
                    'extracted_query_token': ExtractedQueryToken(),
                    'extracted_websockets': ExtractedWebsockets(),
                    'verified': PhoneVerified(),
                    'verified_phone': VerifiedPhoneWithLink(request=request),
                }
            )
            .with_relations(
                {
                    'verified': {
                        'verified_phone': [
                            'db_connected',
                            'extracted_websockets',
                            {'extracted_token_phone': 'extracted_query_token'},
                        ]
                    }
                }
            )
        )
