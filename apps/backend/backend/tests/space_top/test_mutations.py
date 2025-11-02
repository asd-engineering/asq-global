"""
backend.tests.space_top.test_mutations
"""

import http

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestEditTopSpacesMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space_top/queries/edit_top_spaces.gql'

    @staticmethod
    async def _get_space_ids(conn):
        spaces = await conn.fetch(
            """
            select  s.space_id
            from    "space" s
            left join space_top st on s.space_id = st.space_id
            where   s.is_active is true
            and     st.space_id is null
            order by random()
            limit   2;
            """
        )
        assert spaces
        return [space['space_id'] for space in spaces]

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_admin',
            'user_is_not_admin',
        ],
    )
    async def test_edit_top_spaces_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        space_ids = await self._get_space_ids(conn)

        account = account_protocol.account
        if test_case == 'user_is_admin':
            account.is_admin = True

        ttftt_engine_context['req']['account'] = account
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'input': {
                    'space_id': space_id,
                    'rank': i,
                }
                for i, space_id in enumerate(space_ids)
            },
        )

        if test_case == 'user_is_not_admin':
            assert result.get('errors') is not None
            assert (
                result['errors'][0]['status_code'] == http.HTTPStatus.FORBIDDEN
            )
            assert not result['data']
        else:
            assert result.get('errors') is None
            assert result['data']['edit_top_spaces'] is not None
            for space in result['data']['edit_top_spaces']:
                assert space['space_id'] in space_ids
                assert space['is_highlighted']
