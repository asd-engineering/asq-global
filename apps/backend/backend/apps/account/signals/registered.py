"""
backend.apps.account.signals.registered
"""

import http

from aiohttp import web

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.chat.stores.protocols import CreatedChatTokensProtocol
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.reflow import Flowable


class Registered(Flowable):
    """
    AccountProtocol |
    CreatedChatTokensProtocol |
    AnalyticsWebhookProtocol |
    UserEventsProtocol -> ( Registered ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _created_account: AccountProtocol
    _created_chat_tokens: CreatedChatTokensProtocol
    _user_events: UserEventsProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = self._created_account.account.model_dump()
        response_data.pop('access_token', None)
        response_data.pop('refresh_token', None)

        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
