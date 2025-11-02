"""
backend.tests.team.test_resolvers
"""

import pytest

from buildpg.asyncpg import BuildPgPool

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAllTeamMembersQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/team/queries/all_team_members.gql'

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
            account_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                limit   1;
                """
            )
            assert account_id
            role_id = await conn.fetchval(
                """
                select  r.role_id
                from    role r
                where role_type = 'VENUE_MANAGER'
                limit   1;
                """
            )
            assert role_id

            record = await conn.fetchrow(
                """
                insert into account_organisation_role(account_id, organisation_id, role_id)
                values      ($1, $2, $3)
                returning   account_id, organisation_id, role_id;
                """,
                account_id,
                organisation_id,
                role_id,
            )
        assert record

    @pytest.mark.asyncio
    async def test_query_success(
        self, ttftt_engine, ttftt_engine_context, db_connected_protocol, redis
    ):
        self._pool = db_connected_protocol.connection

        account_with_organisation = await self._account_with_organisation()
        organisation_id = account_with_organisation.get('organisation_id')
        await self._add_new_team_member(organisation_id)

        ttftt_engine_context['app']['redis'] = redis
        ttftt_engine_context['req']['account'] = AccountModel(
            **account_with_organisation
        )
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        assert result.get('errors') is None
        assert result.get('data').get('all_team_members')
