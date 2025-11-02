"""
backend.tests.social_media.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetAllSocialMediaQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/social_media/queries/all_social_media.gql'

    async def test_get_all_social_media_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={},
        )

        assert result['data']['get_all_social_media']
