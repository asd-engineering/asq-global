"""
backend.tests.coc.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.main import settings


@pytest.mark.asyncio
class TestGetCompaniesResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/coc/queries/get_companies.gql'

    async def test_get_companies_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mock_server,  # conftest fixture
    ):
        settings.MOCK_KVK_SUGGEST = True  # mock KVK response

        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        variables = {'company_name': 'ASQ Global'}

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        assert result['data']['get_companies'] is not None
        assert len(result['data']['get_companies']) == 3
        assert (
            result['data']['get_companies'][0]['legal_name'] == 'ASQ Global B.V.'
        )
        assert result['data']['get_companies'][0]['coc_number'] == '71620850'
        assert result['data']['get_companies'][0]['address'] == 'Amsterdam'
