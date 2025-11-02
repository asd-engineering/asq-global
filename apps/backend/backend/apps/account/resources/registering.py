"""
backend.apps.account.resources.registering
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_account_registration_fields import (
    ExtractedAccountRegistrationFields,
)
from backend.apps.account.signals.registered import Registered
from backend.apps.account.stores.created_account import CreatedAccount
from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.protocols import IntroProtocol
from backend.apps.chat.stores.created_chat_tokens import CreatedChatTokens
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.apps.rel_account_event.stores.created_user_notification_preferences import (
    CreatedUserNotificationPreferences,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.views import action
from backend.utils.permissions import IsAuthenticated, Not


class Registering:
    """
    Mixin which adds an action to register a new Account
    """

    @action('account/registration/', 'POST', permissions=Not(IsAuthenticated))
    async def register_account(self, request: web.Request) -> web.Response:
        """
        Resource for account registering
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._registering_flow(connection, request).resolved(intro)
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
    def _registering_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'analytics_webhook': AnalyticsWebhook(request=request),
                    'created_account': CreatedAccount(request=request),
                    'created_chat_tokens': CreatedChatTokens(),
                    'created_user_notification_preferences': CreatedUserNotificationPreferences(),
                    'db_connected': DBConnector(connection),
                    'extracted_account_fields': ExtractedAccountRegistrationFields(),
                    'registered': Registered(),
                }
            )
            .with_relations(
                {
                    'registered': [
                        {
                            # create user account
                            'created_account': [
                                'db_connected',
                                'extracted_account_fields',
                            ],
                            # issue chat token for the registered user
                            'created_chat_tokens': [
                                'created_account',
                                'db_connected',
                            ],
                            # create user notification preferences
                            'created_user_notification_preferences': [
                                'created_account',
                                'db_connected',
                            ],
                            # send user details to Zapier webhook (analytics data)
                            'analytics_webhook': 'created_account',
                        },
                    ]
                }
            )
        )
