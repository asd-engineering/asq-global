"""
backend.tests.venue_service.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestAllVenueServicesResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/venue_service/queries/all_venue_services.gql'

    @staticmethod
    async def _get_random_venue_id(conn):
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    venue_service vs on v.venue_id = vs.venue_id
            join    system_service ss on vs.system_service_id = ss.system_service_id
            join    working_time wt on wt.venue_id = v.venue_id
            where   wt.open_time between 0 and 1440
            and     wt.close_time between 0 and 1440
            and     ss.is_venue is true
            and     vs.is_inventory_enabled is not null
            and     vs.is_enabled is not null
            and     vs.is_on_demand is not null
            order by random()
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
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        is_fake_venue_id,
        expected_error,
        db_protocol_rollback,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        venue_id = (
            999999
            if is_fake_venue_id
            else await self._get_random_venue_id(conn)
        )

        variables = {'venue_id': venue_id}

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )

        with expected_error:
            # Check the result of query has been successfully retrieved
            assert result['data']['specific_venue']['venue_services']
            assert not result['data']['specific_venue']['venue_services'][0][
                'is_mandatory'
            ]
