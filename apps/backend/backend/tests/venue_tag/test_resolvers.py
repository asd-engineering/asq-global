"""
backend.tests.venue_tag.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAllVenueTagsResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/venue_tag/queries/all_venue_tags.gql'

    @staticmethod
    async def _get_venue_with_tags(conn):
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    venue_tag vt on vt.venue_id = v.venue_id
            join    tag t on t.tag_id = vt.tag_id
            join    tag_translation tt on t.tag_id = tt.tag_id
            where   vt.is_active is true
            order by random()
            limit   1;
            """
        )
        assert venue_id
        return venue_id

    async def test_get_all_venue_tags_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection
        venue_id = await self._get_venue_with_tags(conn)

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'venue_id': venue_id},
        )

        assert result['data']['specific_venue']['venue_tags']
