"""
backend.tests.space.test_customer_favorite_spaces
"""

from typing import Any, Dict

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestCustomerFavoriteSpaces(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space/queries/customer_favorite_spaces.gql'

    _account_with_favorite_spaces: Dict[str, Any]
    _account_without_favorite_spaces: Dict[str, Any]

    @pytest.mark.parametrize(
        'has_pagination',
        [
            False,
            True,
        ],
    )
    async def test_customer_favorite_spaces_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        has_pagination,
    ):
        # setup account with favorite spaces
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                with _inserted_favorite_space as (
                    insert into rel_account_favorite_space(account_id, space_id)
                    values (
                        (select account_id from account order by random() limit 1),
                        (select space_id from "space" order by random() limit 1)
                    )
                    on conflict (account_id, space_id) do update set ts_updated = now()
                    returning account_id
                )
                select  a.*
                from    account a
                where   a.account_id = (select account_id from _inserted_favorite_space)
                """
            )
        assert account

        pagination = (
            {
                'page': 1,
                'size': 2,
            }
            if has_pagination
            else {}
        )

        # Set up request object with account record
        ttftt_engine_context['req']['account'] = AccountModel(**account)

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'pagination': pagination},
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        result_spaces = result.get('data').get('customer_favorite_spaces')
        assert result_spaces
        result_ids = [space['space_id'] for space in result_spaces]

        async with db_connected_protocol.connection.acquire() as conn:
            expected_spaces = await conn.fetch(
                """
                select  s.space_id
                ,       s.space_name
                from    rel_account_favorite_space fs
                join    "space" s using(space_id)
                where   fs.account_id = $1;
                """,
                account['account_id'],
            )

        assert sorted(result_ids) == sorted(
            [space['space_id'] for space in expected_spaces]
        )
