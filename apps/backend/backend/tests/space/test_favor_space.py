"""
backend.tests.space.test_favor_space
"""

from typing import Dict
from typing import Any
import pytest

from buildpg.asyncpg import BuildPgPool

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestFavorSpace(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space/queries/favor_space.gql'

    _pool: BuildPgPool

    _account: Dict[str, Any]

    @pytest.mark.asyncio
    async def test_mutation_success(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        self._pool = db_connected_protocol.connection

        await self._setup_account()

        space_id = await self._not_yet_favorite_space_id()

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(**self._account)

        init_favorite_space_count = await self._favorite_space_count()

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'space_id': space_id},
        )
        assert result.get('errors') is None

        last_favorite_space_count = await self._favorite_space_count()

        # Checks the number of the `rel_account_favorite_space` records has been increased
        # in the database
        assert last_favorite_space_count == init_favorite_space_count + 1

        # Checks the result of mutation has been successfully retrieved
        result_favorite_space = result.get('data').get('favor_space')

        result_account_id = result_favorite_space.get('account_id')
        assert result_account_id == self._account.get('account_id')

        result_space = result_favorite_space.get('space')
        assert isinstance(result_space, dict)

        result_space_id = result_space.get('space_id')
        assert result_space_id == space_id

        # Checks the `rel_account_favorite_space` record has been successfully created
        # in the database
        last_favorite_space = await self._last_favorite_space()
        last_favorite_space_pk = (
            last_favorite_space.get('account_id'),
            last_favorite_space.get('space_id'),
        )
        assert (result_account_id, result_space_id) == last_favorite_space_pk

    @pytest.mark.asyncio
    async def test_mutation_fail_with_wrong_space_id(
        self,
        ttftt_engine,
        ttftt_engine_context,
        db_connected_protocol,
    ):
        self._pool = db_connected_protocol.connection

        await self._setup_account()

        wrong_space_id = 9999999

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(**self._account)

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'space_id': wrong_space_id},
        )
        assert result.get('data') is None
        assert result.get('errors')[0].get('status_code') == 404

        # Checks the `rel_account_favorite_space` record hasn't been created
        # in the database
        last_favorite_space = await self._last_favorite_space()
        last_favorite_space_pk = (
            last_favorite_space.get('account_id'),
            last_favorite_space.get('space_id'),
        )
        account_id = self._account.get('account_id')
        assert (account_id, wrong_space_id) != last_favorite_space_pk

    async def _setup_account(self) -> None:
        async with self._pool.acquire() as conn:
            account = await conn.fetchrow(
                '''
                select
                    account_id,
                    email,
                    first_name,
                    last_name,
                    phone,
                    is_subscribed,
                    locale,
                    social_networks,
                    email_verified,
                    phone_verified,
                    is_pending_update
                from
                    account
                limit 1;
                '''
            )

            assert bool(account)
            self._account = dict(account)

    async def _not_yet_favorite_space_id(self) -> int:
        async with self._pool.acquire() as conn:
            favorite_space_count = await conn.fetchval_b(
                '''
                select
                    s.space_id
                from
                    "space"as s
                where s.space_id not in (
                    select space_id from rel_account_favorite_space where account_id = :account_id
                )
                limit 1;
                ''',
                account_id=self._account.get('account_id'),
            )

        return favorite_space_count

    async def _favorite_space_count(self) -> int:
        async with self._pool.acquire() as conn:
            favorite_space_count = await conn.fetchval(
                """
                select  count(1)
                from    rel_account_favorite_space;
                """
            )

        return favorite_space_count

    async def _last_favorite_space(self) -> Dict[str, Any]:
        async with self._pool.acquire() as conn:
            last_favorite_space = await conn.fetchrow(
                """
                select  account_id, space_id
                from    rel_account_favorite_space
                order   by ts_created desc
                limit   1;
                """
            )

            return dict(last_favorite_space)
