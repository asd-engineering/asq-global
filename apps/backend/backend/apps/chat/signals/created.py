"""
backend.apps.chat.signals.created
"""

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.chat.stores.protocols import (
    ChatProtocol,
    SyncedChatPartiesProtocol,
    ChatMessageProtocol,
)
from backend.reflow import Flowable


class Created(Flowable):
    """
    ChatProtocol |
    SyncedChatPartiesProtocol |
    ChatMessageProtocol |
    AnalyticsWebhookProtocol -> ( Created ) -> GraphOutroProtocol
    """

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _chat: ChatProtocol
    _chat_message: ChatMessageProtocol
    _synced_chat_parties: SyncedChatPartiesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._chat.chat_record.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
