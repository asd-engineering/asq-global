"""
backend.tests.event.test_mutations
"""

from typing import Dict
from typing import Any
import pytest

from buildpg.asyncpg import BuildPgPool

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestClearAllNotificationsMutation(GQLReadingMixin):
    """
    Test for the `read_notification` query
    """

    GQL_FILE_PATH = 'tests/event/queries/clear_all_notifications.gql'

    _pool: BuildPgPool

    _account_with_event: Dict[str, Any]
    _event_notification_data: Dict[str, Any]

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        self._pool = db_connected_protocol.connection

        await self._setup_event_notification()

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **self._account_with_event
        )
        venue_id = self._event_notification_data.get('venue_id')
        assert venue_id
        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'venue_id': venue_id},
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None
        assert result.get('data').get('clear_all_notifications')
        assert result['data']['clear_all_notifications'][0].get('is_deleted')

    async def _setup_event_notification(self) -> None:
        async with self._pool.acquire() as conn:
            vendor_id = await conn.fetchval(
                '''
                select  aor.account_id
                from    account_organisation_role aor
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                order by random()
                limit 1;
                '''
            )
            assert vendor_id

            event_notification_data = await conn.fetchrow(
                '''
                insert into event_notification(
                    account_id
                ,   venue_id
                ,   booking_id
                ,   event_name
                ,   event_type
                ,   event_status
                ,   is_read
                ,   is_deleted
                )
                values (
                    $1
                ,   (
                        select  v.venue_id
                        from    venue v
                        join    organisation o on v.organisation_id = o.organisation_id
                        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                        where   aor.account_id = $1
                        limit   1
                    )
                ,   (select booking_id from booking order by random() limit 1)
                ,   'booking_passed'
                ,   'NOTIFICATION'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   false
                ,   false
                )
                returning event_notification_id, account_id, venue_id;
                ''',
                vendor_id,
            )
            assert event_notification_data
            self._event_notification_data = dict(event_notification_data)

            account = await conn.fetchrow(
                '''
                select  a.*
                from    account as a
                join    event_notification using (account_id)
                where   a.account_id = $1
                limit   1;
                ''',
                vendor_id,
            )
            assert account
            self._account_with_event = dict(account)


@pytest.mark.asyncio
class TestDeleteNotificationMutation(GQLReadingMixin):
    """
    Test for the `read_notification` query
    """

    GQL_FILE_PATH = 'tests/event/queries/delete_notification.gql'

    _pool: BuildPgPool

    _account_with_event: Dict[str, Any]
    _event_notification_data: Dict[str, Any]

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        self._pool = db_connected_protocol.connection

        await self._setup_event_notification()

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **self._account_with_event
        )
        event_notification_id = self._event_notification_data.get(
            'event_notification_id'
        )
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'event_notification_id': event_notification_id},
        )
        assert result.get('errors') is None
        assert result.get('data').get('delete_notification')
        assert result['data']['delete_notification'].get('is_deleted')

    async def _setup_event_notification(self) -> None:
        async with self._pool.acquire() as conn:
            vendor_id = await conn.fetchval(
                '''
                select  aor.account_id
                from    account_organisation_role aor
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                order by random()
                limit 1;
                '''
            )
            assert vendor_id

            event_notification_data = await conn.fetchrow(
                '''
                insert into event_notification(
                    account_id
                ,   venue_id
                ,   booking_id
                ,   event_name
                ,   event_type
                ,   event_status
                ,   is_read
                ,   is_deleted
                )
                values (
                    $1
                ,   (
                        select  v.venue_id
                        from    venue v
                        join    organisation o on v.organisation_id = o.organisation_id
                        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                        where   aor.account_id = $1
                        limit   1
                    )
                ,   (select booking_id from booking order by random() limit 1)
                ,   'booking_passed'
                ,   'NOTIFICATION'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   false
                ,   false
                )
                returning event_notification_id, account_id, venue_id;
                ''',
                vendor_id,
            )
            assert event_notification_data
            self._event_notification_data = dict(event_notification_data)

            account = await conn.fetchrow(
                '''
                select  a.*
                from    account as a
                join    event_notification using (account_id)
                where   a.account_id = $1
                limit   1;
                ''',
                vendor_id,
            )
            assert account
            self._account_with_event = dict(account)


@pytest.mark.asyncio
class TestReadNotificationMutation(GQLReadingMixin):
    """
    Test for the `read_notification` query
    """

    GQL_FILE_PATH = 'tests/event/queries/read_notification.gql'

    _pool: BuildPgPool

    _account_with_event: Dict[str, Any]
    _event_notification_data: Dict[str, Any]

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        self._pool = db_connected_protocol.connection

        await self._setup_event_notification()

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **self._account_with_event
        )
        event_notification_id = self._event_notification_data.get(
            'event_notification_id'
        )
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'event_notification_ids': [event_notification_id]},
        )
        assert result.get('errors') is None
        assert result.get('data').get('read_notification')
        assert result['data']['read_notification'][0].get('is_read')

    async def _setup_event_notification(self) -> None:
        async with self._pool.acquire() as conn:
            vendor_id = await conn.fetchval(
                '''
                select  aor.account_id
                from    account_organisation_role aor
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                order by random()
                limit 1;
                '''
            )
            assert vendor_id

            event_notification_data = await conn.fetchrow(
                '''
                insert into event_notification(
                    account_id
                ,   venue_id
                ,   booking_id
                ,   event_name
                ,   event_type
                ,   event_status
                ,   is_read
                ,   is_deleted
                )
                values (
                    $1
                ,   (
                        select  v.venue_id
                        from    venue v
                        join    organisation o on v.organisation_id = o.organisation_id
                        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                        where   aor.account_id = $1
                        limit   1
                    )
                ,   (select booking_id from booking order by random() limit 1)
                ,   'booking_passed'
                ,   'NOTIFICATION'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   false
                ,   false
                )
                returning event_notification_id, account_id, venue_id;
                ''',
                vendor_id,
            )
            assert event_notification_data
            self._event_notification_data = dict(event_notification_data)

            account = await conn.fetchrow(
                '''
                select  a.*
                from    account as a
                join    event_notification using (account_id)
                where   a.account_id = $1
                limit   1;
                ''',
                vendor_id,
            )
            assert account
            self._account_with_event = dict(account)
