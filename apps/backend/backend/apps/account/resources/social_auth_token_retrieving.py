"""
backend.apps.account.resources.social_auth_token_retrieving
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_social_network import (
    ExtractedSocialNetwork,
)
from backend.apps.account.extractors.extracted_social_registration_payload import (
    ExtractedSocialRegistrationPayload,
)
from backend.apps.account.signals.social_auth_token_retrieved import (
    SocialAuthTokenRetrieved,
)
from backend.apps.account.stores.account_last_seen import AccountLastSeen
from backend.apps.account.stores.social_auth_token import SocialAuthToken
from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.base.protocols import IntroProtocol
from backend.apps.chat.stores.created_chat_tokens import CreatedChatTokens
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores import db_transaction_wrapper
from backend.apps.rel_account_event.stores.created_user_notification_preferences import (
    CreatedUserNotificationPreferences,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import IsAuthenticated
from backend.utils.permissions import Not
from backend.utils.views import action


class SocialAuthTokenRetrieving:
    """
    Mixin which adds an action to retrieve the social auth token via OAuth
    """

    @action(
        'account/oauth/{network}/', 'POST', permissions=Not(IsAuthenticated)
    )
    async def retrieve_social_auth_token(
        self, request: web.Request
    ) -> web.Response:
        """
        Resource for the social auth token retrieving
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._social_auth_token_retrieving_flow(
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
    def _social_auth_token_retrieving_flow(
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
                    'created_chat_tokens': CreatedChatTokens(),
                    'created_user_notification_preferences': CreatedUserNotificationPreferences(),
                    'db_connected': DBConnector(connection),
                    'extracted_social_network': ExtractedSocialNetwork(),
                    'extracted_social_registration_payload': ExtractedSocialRegistrationPayload(),
                    'last_seen': AccountLastSeen(),
                    'social_auth_token_retrieved': SocialAuthTokenRetrieved(),
                    'social_auth_token': SocialAuthToken(request=request),
                }
            )
            .with_relations(
                {
                    'social_auth_token_retrieved': [
                        {
                            # get access and refresh tokens
                            'social_auth_token': [
                                'db_connected',
                                'extracted_social_network',
                                'extracted_social_registration_payload',
                            ],
                            # register the login action to the ts_last_seen column
                            'last_seen': [
                                'db_connected',
                                'social_auth_token',
                            ],
                            # create user notification preferences
                            'created_user_notification_preferences': [
                                'social_auth_token',
                                'db_connected',
                            ],
                            # create user chat tokens in case of social network signup
                            'created_chat_tokens': [
                                'social_auth_token',
                                'db_connected',
                            ],
                            # send user details to Zapier webhook (analytics data)
                            'analytics_webhook': 'social_auth_token',
                        },
                    ]
                }
            )
        )
