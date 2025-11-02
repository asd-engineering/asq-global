"""
backend.tests.test_blacklist_state
"""

import pytest

from backend.utils.blacklist import BlacklistState


@pytest.mark.asyncio
class TestBlacklistState:
    async def test_state_is_singleton(
        self,
        blacklist_state,  # conftest fixture
    ):
        state_again = BlacklistState()
        assert blacklist_state == state_again

    async def test_state_populate(
        self,
        blacklist_state,  # conftest fixture
        web_app,  # conftest fixture
    ):
        await blacklist_state.populate(web_app)

        assert blacklist_state.emails is not None
        assert blacklist_state.ip_addresses is not None

    async def test_state_can_be_modified(
        self,
        blacklist_state,  # conftest fixture
    ):
        email = 'test_asq.global'
        blacklist_state.emails.add(email)
        assert email in blacklist_state.emails

        ip_address = '0.0.0.0'
        blacklist_state.ip_addresses.add(ip_address)
        assert ip_address in blacklist_state.ip_addresses
