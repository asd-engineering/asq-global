"""
backend.tests.test_graphql_subscriptions_state
"""

import pytest

from backend.utils.graphql_subscription_state import GraphQLSubscriptionState


@pytest.mark.asyncio
class TestGraphQLSubscriptionsState:
    async def test_state_is_singleton(
        self,
        global_subscription_state,  # conftest fixture
    ):
        state_again = GraphQLSubscriptionState()
        assert global_subscription_state == state_again

    async def test_state_populate(
        self,
        global_subscription_state,  # conftest fixture
        web_app,  # conftest fixture
    ):
        global_subscription_state._bookings = {}
        global_subscription_state._notifications = {}

        await global_subscription_state.populate(web_app)

        assert global_subscription_state.notifications
        assert global_subscription_state.bookings

    async def test_state_can_be_modified(
        self,
        global_subscription_state,  # conftest fixture
    ):
        global_subscription_state.notifications[1] = 1
        assert global_subscription_state.notifications[1] == 1

        global_subscription_state.bookings[1] = {'something': 'test'}
        assert global_subscription_state.bookings[1] == {'something': 'test'}
