"""
backend.tests.tag.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetAllTagsQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/tag/queries/all_tags.gql'

    async def test_get_all_tags_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={},
        )

        assert result['data']['get_all_tags']
