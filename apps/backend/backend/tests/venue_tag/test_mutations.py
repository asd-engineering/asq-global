"""
backend.tests.venue_tag.test_mutations
"""

import http

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAddVenueTagsMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/venue_tag/queries/add_venue_tags.gql'

    @staticmethod
    async def _get_venue_id(conn):
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    venue_tag vt on vt.venue_id = v.venue_id
            join    tag t on t.tag_id = vt.tag_id
            join    tag_translation tt on t.tag_id = tt.tag_id
            order by random()
            limit   1;
            """
        )
        assert venue_id
        return venue_id

    @staticmethod
    async def _get_tag_ids(conn):
        tag_ids = await conn.fetch(
            """
            select  tag_id
            from    tag
            order   by random()
            limit   2;
            """
        )
        assert tag_ids
        return [tag['tag_id'] for tag in tag_ids]

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_logged_in',
            'user_is_not_logged_in',
        ],
    )
    async def test_add_venue_tags_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        venue_id = await self._get_venue_id(conn)
        tag_ids = await self._get_tag_ids(conn)

        account = (
            account_protocol.account if test_case == 'user_logged_in' else None
        )
        ttftt_engine_context['req']['account'] = account
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'venue_id': venue_id,
                'tag_ids': tag_ids,
            },
        )

        if test_case == 'user_is_not_logged_in':
            assert result.get('errors') is not None
            assert (
                result['errors'][0]['status_code']
                == http.HTTPStatus.UNAUTHORIZED
            )
            assert not result['data']
        else:
            assert result.get('errors') is None
            assert len(result['data']['add_venue_tags']) == 2
