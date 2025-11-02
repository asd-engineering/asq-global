"""
backend.apps.account.signals.social_auth_token_retrieved
"""

import http

from aiohttp import web

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.chat.stores.protocols import CreatedChatTokensProtocol
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.reflow import Flowable


class SocialAuthTokenRetrieved(Flowable):
    """
    AccountProtocol |
    CreatedChatTokensProtocol |
    AnalyticsWebhookProtocol |
    UserEventsProtocol -> ( SocialAuthTokenRetrieved ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _created_chat_tokens: CreatedChatTokensProtocol
    _social_auth_token: AccountProtocol
    _user_events: UserEventsProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._social_auth_token.account.model_dump()
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
