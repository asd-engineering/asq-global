"""
backend.tests.rel_account_event.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAllUserNotificationsQuery(GQLReadingMixin):
    """
    Test for the `get_all_user_notifications` query
    """

    GQL_FILE_PATH = (
        'tests/rel_account_event/queries/get_all_user_notifications.gql'
    )

    @pytest.mark.asyncio
    async def test_get_all_user_notifications_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        account_protocol,  # conftest fixture
    ):
        # Set up request object with account record
        ttftt_engine_context['req']['account'] = account_protocol.account

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None
        events = result.get('data').get('get_all_user_system_notifications')
        assert events
        for event in events:
            assert event.get('is_enabled')
