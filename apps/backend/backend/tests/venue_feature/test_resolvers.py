"""
backend.tests.venue_feature.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestAllVenueFeaturesResolver(GQLReadingMixin):
    """
    Test for the `venue_features` resolver field
    """

    GQL_FILE_PATH = 'tests/venue_feature/queries/all_venue_features.gql'

    @staticmethod
    async def _get_random_venue_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            venue_id = await conn.fetchval(
                """
                select  v.venue_id
                from    venue v
                join    venue_feature vf on v.venue_id = vf.venue_id
                join    working_time wt on v.venue_id = wt.venue_id
                where   wt.open_time < 1439 and wt.close_time < 1439 and wt.close_time > wt.open_time
                limit   1;
                """
            )
        assert venue_id is not None
        return venue_id

    @pytest.mark.parametrize(
        'is_fake_venue_id,expected_error',
        [
            # Valid venue_id
            (False, not_raises(Exception)),
            # Invalid venue_id
            (True, pytest.raises(TypeError)),
        ],
    )
    async def test_venue_features_resolver(
        self,
        ttftt_engine,
        ttftt_engine_context,
        is_fake_venue_id,
        expected_error,
        db_connected_protocol,
    ):
        venue_id = (
            999999
            if is_fake_venue_id
            else await self._get_random_venue_id(db_connected_protocol)
        )

        with expected_error:
            variables = {'venue_id': venue_id}

            result = await ttftt_engine.execute(
                self._read_gql(),
                context=ttftt_engine_context,
                variables=variables,
            )
            # Check the result of query has been successfully retrieved
            assert result['data']['specific_venue']['venue_features']
