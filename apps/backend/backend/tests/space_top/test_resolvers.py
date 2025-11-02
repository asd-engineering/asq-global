"""
backend.tests.space_top.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetTopSpacesResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space_top/queries/get_top_spaces.gql'

    async def test_get_all_feedbacks_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        assert len(result['data']['get_top_spaces'])
