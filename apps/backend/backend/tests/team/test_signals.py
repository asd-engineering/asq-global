"""
backend.tests.team.test_signals
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.stores.protocols import (
    AccountsProtocol,
)
from backend.apps.base.protocols import (
    GraphOutroProtocol,
)
from backend.apps.chat.stores.protocols import (
    UpdatedChatParticipantsProtocol,
)
from backend.apps.team.signals.listed import Listed


@pytest.mark.asyncio
class TestSignals:
    _account = {
        'account_id': 15,
        'email': 'test@asq.global',
        'first_name': 'rr9jdOmesyD',
        'last_name': 'J33zDoDYzPv2Y5',
        'phone': None,
        'is_subscribed': False,
        'locale': 'NL',
        'social_networks': None,
        'email_verified': True,
        'phone_verified': True,
        'is_pending_update': True,
        'role_type': None,
        'organisation_id': None,
        'access_token': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9',
        'refresh_token': '1wFQKD814C22LXkL3l5a-uANrg6zOBlQwEhDYomiKZA',
    }

    def _get_input_protocols_for_listed(self):
        return (
            AccountsProtocol(accounts=[AccountModel(**self._account)]),
            UpdatedChatParticipantsProtocol(are_updated=True),
        )

    @pytest.mark.parametrize(
        'signal_class,expected_output_protocol',
        [
            (
                Listed,
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(self, signal_class, expected_output_protocol):
        signal_ = signal_class()

        (
            accounts_protocol,
            updated_chat_participants_protocol,
        ) = self._get_input_protocols_for_listed()
        signal_.input(accounts_protocol)
        assert not signal_.is_active()

        signal_.input(updated_chat_participants_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
