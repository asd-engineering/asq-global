"""
backend.tests.event.test_get_day_overview
"""

import pytest

from buildpg.asyncpg import BuildPgPool

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetDayOverview(GQLReadingMixin):
    """
    Test for the `get_day_overview` query
    """

    GQL_FILE_PATH = 'tests/event/queries/get_day_overview.gql'

    _pool: BuildPgPool

    async def _setup_vendor_event(self):
        async with self._pool.acquire() as conn:
            record = await conn.fetchrow(
                """
                select  a.*, v.venue_id, b.booking_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    space s on v.venue_id = s.venue_id
                join    booking b on s.space_id = b.space_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1;
                """
            )
            assert record

            await conn.fetchrow(
                """
                delete from event_notification
                where venue_id= $1
                and event_name = 'day_overview'
                """,
                record.get('venue_id'),
            )

            venue_id = await conn.fetchval(
                '''
                insert into event_notification(
                    account_id
                ,   venue_id
                ,   space_id
                ,   booking_id
                ,   event_name
                ,   event_type
                ,   event_status
                ,   is_read
                ,   is_deleted
                )
                values (
                    $1
                ,   $2
                ,   null
                ,   $3
                ,   'day_overview'
                ,   'NOTIFICATION'::eventtypes
                ,   'EXPIRED'::eventstatuses
                ,   false
                ,   false
                )
                returning venue_id;
                ''',
                record.get('account_id'),
                record.get('venue_id'),
                record.get('booking_id'),
            )
            assert venue_id

            booking = await conn.fetchrow(
                '''
                update booking b
                set booking_start = now()
                ,   booking_status = 'PAID'::bookingstatuses
                where b.booking_id = $1
                returning b.*
                ''',
                record.get('booking_id'),
            )
            assert booking
            account = await conn.fetchrow(
                '''
                select  a.*
                from    account as a
                join    event_notification using (account_id)
                where   a.account_id = $1
                limit   1;
                ''',
                record.get('account_id'),
            )
            assert account
            return account, venue_id, record.get('booking_id')

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        self._pool = db_connected_protocol.connection

        (
            account_with_event,
            venue_id,
            booking_id,
        ) = await self._setup_vendor_event()

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **account_with_event
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'venue_id': venue_id},
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_day_overview')
