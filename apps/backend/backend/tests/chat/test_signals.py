"""
backend.tests.chat.test_signals
"""

import pytest

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.chat.models import ChatModel
from backend.apps.chat.signals.created import Created
from backend.apps.chat.stores.protocols import (
    ChatProtocol,
    SyncedChatPartiesProtocol,
    ChatMessageProtocol,
)
from backend.apps.chat.types import ChatType


@pytest.mark.asyncio
class TestSignals:
    _chat_record = {
        'chat_id': 1,
        'chat_type': ChatType.BOOKING.value,
        'channel_id': '3697tashkljf92',
        'organisation_id': 1,
        'customer_id': 1,
        'entity_id': 1,
        'is_deleted': False,
    }

    def _get_chat_protocol(self):
        return ChatProtocol(chat_record=ChatModel(**self._chat_record))

    async def test_created_signal(self):
        signal_ = Created()

        chat_protocol = self._get_chat_protocol()
        signal_.input(chat_protocol)
        assert not signal_.is_active()

        analytics_webhook_protocol = AnalyticsWebhookProtocol(
            analytics_data={}
        )
        signal_.input(analytics_webhook_protocol)
        assert not signal_.is_active()

        synced_chat_parties_protocol = SyncedChatPartiesProtocol(
            are_synced=False, user_ids=[]
        )
        signal_.input(synced_chat_parties_protocol)
        assert not signal_.is_active()

        chat_message_protocol = ChatMessageProtocol(
            chat=chat_protocol.chat_record, message=None, is_message_sent=False
        )
        signal_.input(chat_message_protocol)
        assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, GraphOutroProtocol)
        assert hasattr(result, 'response')
        assert result.is_ready
