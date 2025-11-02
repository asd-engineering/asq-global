"""
backend.tests.event.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAllNotificationQuery(GQLReadingMixin):
    """
    Test for the `get_notifications` query
    """

    GQL_FILE_PATH = 'tests/event/queries/get_notifications.gql'

    @staticmethod
    async def _setup_vendor_event(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            vendor = await conn.fetchrow(
                """
                select  a.*, o.organisation_id, r.role_type, v.venue_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                where   a.account_state = 'VENDOR'::accountstates
                and     r.role_type = 'OWNER'::roletype
                order by random()
                limit 1;
                """
            )
            assert vendor
            vendor_id = vendor['account_id']
            venue_id = vendor['venue_id']
            organisation_id = vendor['organisation_id']
            assert venue_id

            event = await conn.fetchval(
                '''
                insert into event_notification(
                    account_id
                ,   venue_id
                ,   booking_id
                ,   organisation_id
                ,   event_name
                ,   event_type
                ,   event_status
                ,   is_read
                ,   is_deleted
                )
                values (
                    $1
                ,   $2
                ,   (select booking_id from booking order by random() limit 1)
                ,   $3
                ,   'order_paid'
                ,   'NOTIFICATION'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   false
                ,   false
                )
                returning venue_id;
                ''',
                vendor_id,
                venue_id,
                organisation_id,
            )
            assert event

        return vendor, venue_id

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        vendor_with_event, venue_id = await self._setup_vendor_event(
            db_connected_protocol
        )

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **vendor_with_event
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'venue_id': venue_id},
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_notifications')


@pytest.mark.asyncio
class TestGetSystemNotificationsQuery(GQLReadingMixin):
    """
    Test for the `get_system_notifications` query
    """

    GQL_FILE_PATH = 'tests/event/queries/get_system_notifications.gql'

    @pytest.mark.asyncio
    async def test_get_system_notifications_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None
        assert result.get('data').get('get_system_notifications')
