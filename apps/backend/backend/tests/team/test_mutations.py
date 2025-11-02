"""
backend.tests.team.test_mutations
"""

import pytest

from buildpg.asyncpg import BuildPgPool

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestSendTeamMateInvitations(GQLReadingMixin):
    """
    Test for the `send_teammate_invitations` query
    """

    GQL_FILE_PATH = 'tests/team/queries/send_teammate_invitations.gql'

    _pool: BuildPgPool

    async def _account_with_organisation(self):
        async with self._pool.acquire() as conn:
            record = await conn.fetchrow(
                """
                select  a.*, r.role_type, o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1;
                """
            )
        assert record
        return dict(record)

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        redis,  # conftest fixture
        mocked_socket_manager,  # conftest fixture
    ):
        self._pool = db_connected_protocol.connection

        account_with_organisation = await self._account_with_organisation()

        ttftt_engine_context['app']['redis'] = redis
        ttftt_engine_context['app']['nats'] = mocked_socket_manager
        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(
            **account_with_organisation
        )
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'emails': ['newtest@gmail.com']},
        )

        assert result.get('errors') is None
        assert result.get('data').get('send_teammate_invitations')
        assert result['data']['send_teammate_invitations'][0]['email']

        # check the user chat token is generated successfully
        assert result['data']['send_teammate_invitations'][0]['chat_token']


@pytest.mark.asyncio
class TestDeleteTeamMember(GQLReadingMixin):
    """
    Test for the `delete_team_member` query
    """

    GQL_FILE_PATH = 'tests/team/queries/delete_team_member.gql'

    _pool: BuildPgPool

    async def _account_with_organisation(self):
        async with self._pool.acquire() as conn:
            record = await conn.fetchrow(
                """
                select  a.*, r.role_type, o.organisation_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    role r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                where   r.role_type = 'OWNER'
                order by random()
                limit   1;
                """
            )
        assert record
        return dict(record)

    async def _add_new_team_member(self, organisation_id):
        async with self._pool.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.account_id, a.email
                from    account a
                limit   1;
                """
            )
            assert account
            role_id = await conn.fetchval(
                """
                select  r.role_id
                from    role r
                where role_type = 'VENUE_MANAGER'
                limit   1;
                """
            )
            assert role_id

            # Delete if exists after test_all_team_member test
            await conn.fetchval(
                """
                delete from account_organisation_role
                where account_id = $1
                and   role_id = $2;
                """,
                account.get('account_id'),
                role_id,
            )

            await conn.fetchrow(
                """
                insert into account_organisation_role(account_id, organisation_id, role_id)
                values      ($1, $2, $3)
                returning   account_id, organisation_id, role_id;
                """,
                account.get('account_id'),
                organisation_id,
                role_id,
            )
        return account

    @pytest.mark.asyncio
    async def test_query_success(
        self, ttftt_engine, ttftt_engine_context, db_connected_protocol, redis
    ):
        self._pool = db_connected_protocol.connection

        account_with_organisation = await self._account_with_organisation()
        organisation_id = account_with_organisation.get('organisation_id')
        team_member_account = await self._add_new_team_member(organisation_id)
        email = team_member_account.get('email')

        ttftt_engine_context['app']['redis'] = redis
        ttftt_engine_context['req']['account'] = AccountModel(
            **account_with_organisation
        )
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'email': email},
        )

        assert result.get('errors') is None
        assert result.get('data').get('delete_team_member')
        result_records = result.get('data').get('delete_team_member')
        assert email not in (record.get('email') for record in result_records)
