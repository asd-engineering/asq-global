"""
backend.tests.booking_account.test_signals
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking_account.signals.created_payer import CreatedPayer
from backend.apps.booking_account.signals.read import Read
from backend.apps.booking_account.stores.protocols import (
    BookingAccountProtocol,
)
from backend.apps.chat.stores.protocols import (
    CreatedChatTokensProtocol,
    UpdatedChatParticipantsProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_payer_protocol():
        payer = {
            'account_id': 2,
            'email': 'test@asq.global',
            'first_name': 'vtw6boujhixxggmzQNf',
            'last_name': '43ytkszfsjghsjfh',
            'phone': None,
            'is_subscribed': True,
            'locale': 'EN',
            'social_networks': {},
            'email_verified': True,
            'phone_verified': False,
            'is_pending_update': False,
            'role_type': None,
            'organisation_id': None,
            'account_state': 'VENDOR',
        }
        return BookingAccountProtocol(payer=AccountModel(**payer), booker=None)

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (CreatedPayer, '_get_payer_protocol', GraphOutroProtocol),
            (Read, '_get_payer_protocol', GraphOutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class == CreatedPayer:
            created_chat_tokens_protocol = CreatedChatTokensProtocol(
                are_tokens_created=True
            )
            signal_.input(created_chat_tokens_protocol)
            assert not signal_.is_active()

            updated_chat_participants_protocol = (
                UpdatedChatParticipantsProtocol(are_updated=False)
            )
            signal_.input(updated_chat_participants_protocol)
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
