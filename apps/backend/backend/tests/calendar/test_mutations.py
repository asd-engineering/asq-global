"""
backend.tests.calendar.test_mutations
"""

import jwt
import pytest

from backend.apps.account.models import AccountModel
from backend.apps.calendar.types import CalendarProviderType
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.main import settings
from backend.tests.calendar_client_mock import (
    DUMMY_CALENDAR_ACCESS_TOKEN,
    DUMMY_CALENDAR,
    DUMMY_CALENDAR_PROFILE_ID,
    DUMMY_CALENDAR_REFRESH_TOKEN,
    DUMMY_CALENDAR_PROVIDER_NAME,
    MockedClient,
    DUMMY_CALENDAR_ID,
)


@pytest.mark.asyncio
class TestGetCalendarAuthCodeLink(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/calendar/queries/get_calendar_auth_code_link.gql'

    async def test_get_calendar_auth_code_link_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        get_vendor,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        monkeypatch,
    ):
        conn = db_protocol_rollback.connection

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = AccountModel.model_validate(get_vendor)
        ttftt_engine_context['req'] = req

        # get space ID
        space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            join    account a on aor.account_id = a.account_id
            where   a.account_id = $1
            order by random()
            limit   1;
            """,
            get_vendor.account_id,
        )
        assert space_id

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'input': {
                    'space_id': space_id,
                    'provider_name': CalendarProviderType.GOOGLE.value,
                }
            },
            context=ttftt_engine_context,
        )

        assert result['data']['get_calendar_auth_code_link']['auth_code_link']


@pytest.mark.asyncio
class TestCreateSpaceCalendarMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/calendar/queries/create_space_calendar.gql'

    async def test_create_space_calendar_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        monkeypatch,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )

            record = await conn.fetchrow(
                """
                select  a.*, s.space_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                join    booking b on o.organisation_id = b.organisation_id
                order by random()
                limit   1;
                """
            )
            assert record
            space_id = record['space_id']
            DUMMY_CALENDAR['profile_name'] = record['email']

            # insert calendar access
            await conn.execute(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), $6, 'google';
                """,
                record['account_id'],
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = AccountModel.model_validate(dict(record))
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'auth_code': 'd8aFq2Ln9a7opyg6Vq4ouUQW_zPeoY0M',
                'space_id': space_id,
                'state_token': jwt.encode(
                    {'provider_name': CalendarProviderType.GOOGLE.value},
                    settings.CALENDAR_STATE_SECRET,
                ),
            },
            context=ttftt_engine_context,
        )
        assert result['data']['create_space_calendar']['space_id'] == space_id
        assert (
            result['data']['create_space_calendar']['account_id']
            == record['account_id']
        )
        assert result['data']['create_space_calendar']['is_synchronized']
        assert not result['data']['create_space_calendar']['calendar_deleted']
        assert result['data']['create_space_calendar']['is_new']

        # clean table after test
        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )


@pytest.mark.asyncio
class TestSyncSpaceCalendarMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/calendar/queries/sync_space_calendar.gql'

    async def test_create_space_calendar_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        monkeypatch,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )

            record = await conn.fetchrow(
                """
                select  a.*, s.space_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                join    booking b on o.organisation_id = b.organisation_id
                order by random()
                limit   1;
                """
            )
            assert record
            space_id = record['space_id']

            # insert calendar access
            await conn.execute(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), $6, 'google';
                """,
                record['account_id'],
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = AccountModel.model_validate(dict(record))
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'space_id': space_id,
                'calendar_id': DUMMY_CALENDAR_ID,
            },
            context=ttftt_engine_context,
        )

        assert result['data']['sync_space_calendar']['space_id'] == space_id
        assert (
            result['data']['sync_space_calendar']['account_id']
            == record['account_id']
        )
        assert result['data']['sync_space_calendar']['is_synchronized']
        assert not result['data']['sync_space_calendar']['calendar_deleted']
        assert not result['data']['sync_space_calendar']['is_new']

        # clean table after test
        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )


@pytest.mark.asyncio
class TestUnlinkCalendar(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/calendar/queries/unlink_calendar.gql'

    @pytest.mark.parametrize(
        'rollback_selected',
        [True, False],
    )
    async def test_unlink_calendar_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        rollback_selected,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )

            record = await conn.fetchrow(
                """
                select  a.*, s.space_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    "space" s on v.venue_id = s.venue_id
                join    space_availability sa on s.space_id = sa.space_id
                order by random()
                limit   1;
                """
            )
            assert record
            space_id = record['space_id']

            # insert calendar access
            access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), $6, 'google'
                returning *;
                """,
                record['account_id'],
                record['space_id'],
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert access

            calendar = await conn.fetchrow(
                """
                insert into space_calendar(
                    space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized
                )
                select $1, $2, $3, 'Test calendar', true
                returning *;
                """,
                access['space_id'],
                DUMMY_CALENDAR_ID,
                access['space_calendar_access_id'],
            )
            assert calendar
            assert calendar.get('calendar_id')

            if rollback_selected:
                # prepare rel_space_availability_calendar records for rollback
                await conn.execute(
                    """
                    insert into rel_space_availability_calendar(space_availability_id, calendar_id)
                    select  sa.space_availability_id
                    ,       $1
                    from    space_availability sa
                    join    "space" s on sa.space_id = s.space_id
                    where   s.space_id = $2
                    limit   1;
                    """,
                    calendar.get('calendar_id'),
                    space_id,
                )

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = AccountModel.model_validate(dict(record))
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'space_id': space_id,
                'has_rollback_selected': rollback_selected,
            },
            context=ttftt_engine_context,
        )
        assert result['data']['unlink_calendar']['space_id'] == space_id
        assert (
            result['data']['unlink_calendar']['account_id']
            == record['account_id']
        )
        assert not result['data']['unlink_calendar']['is_synchronized']

        # check the rollback of the imported events is performed successfully
        async with db_connected_protocol.connection.acquire() as conn:
            assert not await conn.fetch(
                """
                select  sa.*
                from    space_availability sa
                join    "space" s on sa.space_id = s.space_id
                join    rel_space_availability_calendar sac on sac.space_availability_id = sa.space_availability_id
                where   s.space_id = $1;
                """,
                space_id,
            )

            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )


@pytest.mark.asyncio
class TestGetExtendedCalendarPermissions(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/calendar/queries/get_extended_calendar_permissions.gql'
    )

    async def test_get_extended_calendar_permissions_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        get_vendor,  # conftest fixture
        mocked_calendar_client,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        monkeypatch,
    ):
        # set request account
        req = ttftt_engine_context['req']
        req['account'] = AccountModel.model_validate(get_vendor)
        ttftt_engine_context['req'] = req

        async with db_connected_protocol.connection.acquire() as conn:
            # truncate calendar access table
            await conn.execute("""delete from space_calendar_access;""")

            # get space ID
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on aor.account_id = a.account_id
                where   a.account_id = $1
                order by random()
                limit   1;
                """,
                get_vendor.account_id,
            )
            assert space_id

            # insert calendar for the user
            access = await conn.fetchrow(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), $6, 'google'
                returning *;
                """,
                get_vendor.account_id,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )
            assert access

            await conn.execute(
                """
                insert into space_calendar(space_id, calendar_id, space_calendar_access_id, calendar_name)
                select $1, $2, $3, 'Test calendar';
                """,
                access['space_id'],
                DUMMY_CALENDAR_ID,
                access['space_calendar_access_id'],
            )

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'calendar_id': DUMMY_CALENDAR_ID,
                'space_id': space_id,
            },
            context=ttftt_engine_context,
        )

        assert result['data']['get_extended_calendar_permissions'][
            'auth_code_link'
        ]

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )
