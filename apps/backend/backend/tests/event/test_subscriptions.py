"""
backend.tests.event.test_subscriptions
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestUnreadNotificationsSubscription(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/event/queries/unread_notifications.gql'

    @staticmethod
    async def _get_account(conn, has_notifications):
        if has_notifications:
            account = await conn.fetchrow(
                """
                select  a.account_id
                ,       count(en.event_notification_id) as notifications_counter
                from    account a
                join    event_notification en on a.account_id = en.account_id
                where   en.is_read = false
                and     en.is_deleted = false
                group by a.account_id
                order by random()
                limit   1;
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select  a.account_id
                ,       count(en.event_notification_id) as notifications_counter
                from    account a
                left join event_notification en on a.account_id = en.account_id
                where   en.account_id is null
                group by a.account_id
                order by random()
                limit   1;
                """
            )
        assert account
        return account

    @pytest.mark.parametrize('has_notifications', [True, False])
    async def test_subscription(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        has_notifications,
        global_subscription_state,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # Get user account ID
        account = await self._get_account(conn, has_notifications)
        account_id = account['account_id']
        notifications_counter = account['notifications_counter']

        assert (
            global_subscription_state.notifications[account_id]
            == notifications_counter
        )

        # update user notification
        if has_notifications:
            async with db_connected_protocol.connection.acquire() as conn:
                await conn.execute(
                    """
                    update  event_notification en
                    set     ts_updated = now()
                    where   en.account_id = $1
                    """,
                    account_id,
                )
                global_subscription_state.notifications[
                    account_id
                ] = notifications_counter

        variables = {
            'venue_id': None,
            'account_id': account_id,
        }

        async_generator = ttftt_engine.subscribe(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        async for result in async_generator:
            assert (
                result['data']['unread_notifications']['count']
                == notifications_counter
            )
            await async_generator.aclose()
