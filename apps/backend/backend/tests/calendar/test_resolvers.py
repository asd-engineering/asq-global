"""
backend.tests.calendar.test_resolvers
"""

import datetime

import pytest

from backend.apps.calendar.types import CalendarProviderType
from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.calendar_client_mock import (
    DUMMY_CALENDAR_PROFILE_ID,
    DUMMY_CALENDAR_REFRESH_TOKEN,
    DUMMY_CALENDAR_PROVIDER_NAME,
    DUMMY_CALENDAR_ID,
    DUMMY_CALENDAR_ACCESS_TOKEN,
    MockedClient,
    DUMMY_AUTH_CODE,
)


@pytest.mark.asyncio
class TestSpaceCalendarsResolver(GQLReadingMixin):
    GQL_FILE_PATH = ''

    @pytest.mark.parametrize(
        'query', ['specific_space_calendars', 'space_by_slug_calendars']
    )
    async def test_space_calendars(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        get_vendor,  # conftest fixture
        db_connected_protocol,
        query,
    ):
        self.GQL_FILE_PATH = f'tests/calendar/queries/{query}.gql'

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = get_vendor
        ttftt_engine_context['req'] = req

        async with db_connected_protocol.connection.acquire() as conn:
            # truncate calendar access table
            await conn.execute("""delete from space_calendar_access;""")

            # get vendor's space ID
            space = await conn.fetchrow(
                """
                select  s.space_id, s.space_url
                from    "space" s
                join    venue v on s.venue_id = v.venue_id
                join    organisation o on v.organisation_id = o.organisation_id
                join    account_organisation_role aor on o.organisation_id = aor.organisation_id
                join    account a on a.account_id = aor.account_id
                where   a.account_id = $1
                order by random()
                limit   1;
                """,
                get_vendor.account_id,
            )
            assert space
            space_id = space['space_id']
            space_slug = space['space_url']

            # insert calendar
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
                values($1, $2, $3, 'Test calendar');
                """,
                access['space_id'],
                DUMMY_CALENDAR_ID,
                access['space_calendar_access_id'],
            )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'space_id': space_id}
            if query == 'specific_space_calendars'
            else {'slug': space_slug},
            context=ttftt_engine_context,
        )

        if query == 'specific_space_calendars':
            assert result['data']['specific_space']['space_calendars']
        else:
            assert result['data']['specific_instance_by_slug'][
                'space_calendars'
            ]

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )


@pytest.mark.asyncio
class TestExternalCalendarsByProviderNameResolver(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/calendar/queries/get_external_calendars_by_provider_name.gql'
    )

    @pytest.mark.parametrize('has_auth_code', [True, False])
    async def test_get_external_calendars_by_provider_name(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        get_vendor,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        monkeypatch,
        has_auth_code,
    ):
        # set request account
        req = ttftt_engine_context['req']
        req['account'] = get_vendor
        ttftt_engine_context['req'] = req

        monkeypatch.setattr(
            'backend.apps.calendar.stores.calendar_client.Client', MockedClient
        )

        async with db_connected_protocol.connection.acquire() as conn:
            # truncate calendar access table
            await conn.execute("""delete from space_calendar_access;""")

            # get space id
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

            # add access tokens in case when auth code is not provided
            await conn.execute(
                """
                insert into space_calendar_access(
                    account_id, space_id, profile_id, access_token, refresh_token, token_expiration, provider_name,
                    provider_service
                )
                select $1, $2, $3, $4, $5, now(), $6, 'google';
                """,
                get_vendor.account_id,
                space_id,
                DUMMY_CALENDAR_PROFILE_ID,
                DUMMY_CALENDAR_ACCESS_TOKEN,
                DUMMY_CALENDAR_REFRESH_TOKEN,
                DUMMY_CALENDAR_PROVIDER_NAME,
            )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'auth_code': DUMMY_AUTH_CODE if has_auth_code else None,
                'provider_name': CalendarProviderType.GOOGLE.value,
                'space_id': space_id,
            },
            context=ttftt_engine_context,
        )

        assert result['data']['get_external_calendars_by_provider_name']
        assert (
            len(result['data']['get_external_calendars_by_provider_name']) == 1
        )
        assert (
            result['data']['get_external_calendars_by_provider_name'][0][
                'provider_name'
            ]
            == CalendarProviderType.GOOGLE.value
        )

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                delete from space_calendar_access;
                """
            )


@pytest.mark.asyncio
class TestSpacesCalendarDataResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/calendar/queries/get_spaces_calendar_data.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'one_space',
            'many_spaces',
            'venue',
            'has_no_booking_edit_mode_input',
        ],
    )
    async def test_get_spaces_calendar_data_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,
        test_case,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            # get data
            data = await conn.fetch(
                """
                select  v.venue_id, s.*
                from    venue v
                join lateral (
                    select 	array_agg(s.space_id) as space_ids
                    from	"space" s
                    where	s.venue_id = v.venue_id
                ) as s on true
                join    organisation o on v.organisation_id = o.organisation_id
                join    working_time wt on v.venue_id = wt.venue_id
                group by v.venue_id, s.space_ids
                order by random();
                """
            )
            assert data

        venue_id, space_ids = None, None

        if test_case == 'venue':
            venue_id = data[0]['venue_id']

        for result in data:
            if test_case in ('one_space', 'has_no_booking_edit_mode_input'):
                if result['space_ids']:
                    space_ids = result['space_ids'][:1]
                    break
            elif test_case == 'many_spaces':
                if result['space_ids'] and len(result['space_ids']) > 2:
                    space_ids = result['space_ids']
                    break

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'venue_id': venue_id,
                'space_ids': space_ids,
                'year': datetime.datetime.now().year,
                'months': [datetime.datetime.now().month],
                'booking_edit_mode': {'booking_id': 1}
                if test_case != 'has_no_booking_edit_mode_input'
                else None,
            },
            context=ttftt_engine_context,
        )

        assert result['data']['get_spaces_calendar_data']
