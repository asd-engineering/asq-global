"""
backend.tests.feedback.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetAllFeedbacksResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/feedback/queries/all_feedbacks.gql'

    async def test_get_all_feedbacks_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        assert result['data']['get_all_feedbacks']
