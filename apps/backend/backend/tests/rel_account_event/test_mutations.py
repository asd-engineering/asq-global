"""
backend.tests.rel_account_event.test_mutations
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestUpdateUserNotificationPreferencesMutation(GQLReadingMixin):
    """
    Test for the `update_user_notification_preferences` mutation
    """

    GQL_FILE_PATH = 'tests/rel_account_event/queries/update_user_notification_preferences.gql'

    @staticmethod
    async def _get_events(conn, account, test_case):
        events = await conn.fetch(
            """
            select  rae.event_id
            ,       not rae.is_enabled as is_enabled
            from    rel_account_event rae
            join    account a on a.account_id = rae.account_id
            join    "event" e on e.event_id = rae.event_id
            where   a.account_id = $1::int
            and     case when $2::accountstates = 'BOOKER'::accountstates then e.is_booker else e.is_vendor end
            limit   3;
            """,
            account.account_id,
            account.account_state,
        )
        assert events
        return [
            {
                'event_id': event.get('event_id'),
                'is_enabled': event.get('is_enabled')
                if test_case != 'has_no_invalid_input'
                else None,
            }
            for event in events
        ]

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_input',
            'has_no_input',
            'has_no_invalid_input',
        ],
    )
    @pytest.mark.asyncio
    async def test_update_user_notification_preferences_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        # Set up request object with account record
        ttftt_engine_context['req']['account'] = account_protocol.account

        conn = db_protocol_rollback.connection
        events = await self._get_events(
            conn, account_protocol.account, test_case
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'input': events}
            if test_case != 'has_no_input'
            else None,
            context=ttftt_engine_context,
        )
        if test_case != 'has_input':
            assert result.get('data') is None
            assert result.get('errors')
        else:
            assert result.get('errors') is None
            events = result.get('data').get(
                'update_user_notification_preferences'
            )
            assert events
