"""
backend.tests.location.test_mutations
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestUpdateCityDetailsMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/location/queries/update_city_seo.gql'

    @pytest.mark.parametrize(
        'test_case',
        ['user_is_admin', 'user_is_not_admin'],
    )
    async def test_update_city_seo_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        account_protocol,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        test_case,
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            # get random city ID
            city_id = await conn.fetchval(
                """
                select seo_city_id from seo_city order by random() limit 1;
                """
            )
            assert city_id

        account_protocol.account.is_admin = test_case == 'user_is_admin'

        # set request account
        req = ttftt_engine_context['req']
        req['account'] = account_protocol.account
        ttftt_engine_context['req'] = req

        valid_text = 'Test text'

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={
                'input': {
                    'city_id': city_id,
                    'h2': valid_text,
                    'h1': valid_text,
                    'description': valid_text,
                }
            },
            context=ttftt_engine_context,
        )

        if test_case == 'user_is_admin':
            assert result['data']['update_city_seo']['location_id'] == city_id
            assert result['data']['update_city_seo']['h2'] == valid_text
            assert result['data']['update_city_seo']['h1'] == valid_text
            assert (
                result['data']['update_city_seo']['description'] == valid_text
            )
        else:
            assert not result['data']
            assert result['errors']
