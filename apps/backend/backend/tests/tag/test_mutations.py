"""
backend.tests.tag.test_mutations
"""

import http

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAddNewTagMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/tag/queries/add_new_tag.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_is_admin',
            'user_is_not_admin',
        ],
    )
    async def test_add_new_tag_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        account = account_protocol.account
        if test_case == 'user_is_admin':
            account.is_admin = True

        ttftt_engine_context['req']['account'] = account
        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'tag_name_nl': 'unique tag 1',
                'tag_name_en': 'unique tag 1',
                'tag_importance': 10,
            },
        )

        if test_case == 'user_is_not_admin':
            assert result.get('errors') is not None
            assert (
                result['errors'][0]['status_code'] == http.HTTPStatus.FORBIDDEN
            )
            assert not result['data']['add_new_tag']
        else:
            assert result.get('errors') is None
            assert len(result['data']['add_new_tag']) == 1
            assert result['data']['add_new_tag'][0]['tag_id']
            assert result['data']['add_new_tag'][0]['nl'] == 'Unique Tag 1'
            assert result['data']['add_new_tag'][0]['en'] == 'Unique Tag 1'
            assert result['data']['add_new_tag'][0]['importance'] == 10
