"""
backend.tests.test_chain_wrapper
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from mock import Mock
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.utils import exceptions
from backend.utils.graphql_request_context import GraphQLRequestContext

_RESPONSE = {'foo': 'bar'}
_RESPONSE_2 = {'spam': 'eggs'}


async def coroutine(*args, **kwargs):
    return args, kwargs


@pytest.mark.asyncio
class TestEngine:
    @staticmethod
    async def _resolver(parent, args, ctx, info, **kwargs):
        return _RESPONSE if parent.get('foo') else _RESPONSE_2

    @pytest.mark.parametrize(
        'parent,expected_response',
        [({'foo': 'bar'}, _RESPONSE), ({'spam': 'eggs'}, _RESPONSE_2)],
    )
    async def test_wrapper(self, monkeypatch, parent, expected_response):
        args = {}
        pool = Mock()
        pool.acquire = coroutine
        pool.release = coroutine
        ctx = GraphQLRequestContext(
            {
                'is_chain_valid': True,
                'app': {'pool': pool},
                'req': make_mocked_request('POST', '/graphql'),
                'chain': [],
            }
        )
        info = Mock(spec=ResolveInfo)

        wrapped = ChainWrapper(self._resolver)
        monkeypatch.setattr(wrapped, '_start_transaction', coroutine)

        response = await wrapped(parent, args, ctx, info)
        assert response == expected_response

    async def test_wrapped_function_is_not_awaitable(self, ttftt_engine):
        with pytest.raises(exceptions.ProcessingError):

            @ChainWrapper
            def resolve_foo(*args, **kwargs):
                pass

    @pytest.mark.parametrize(
        'test_case',
        [
            'missing_mandatory_argument',
            'not_found',
            'unknown_fields_in_query',
        ],
    )
    async def test_error_response(
        self,
        test_case,
        ttftt_engine,
        ttftt_engine_context,
    ):
        test_case_query_map = {
            'missing_mandatory_argument': 'query specific_space { space_id }',
            'not_found': 'query getSpace($space_id: Int!) { specific_space(space_id: $space_id){ space_id } }',
            'unknown_fields_in_query': 'query foo { bar }',
        }
        test_case_query_variables_map = {
            'missing_mandatory_argument': None,
            'not_found': {'space_id': 999999},
            'unknown_fields_in_query': None,
        }
        test_case_expected_status_code_map = {
            'missing_mandatory_argument': 500,
            'not_found': 404,
            'unknown_fields_in_query': 500,
        }

        result = await ttftt_engine.execute(
            test_case_query_map[test_case],
            context=ttftt_engine_context,
            variables=test_case_query_variables_map[test_case],
        )

        assert result['data'] is None
        assert result['errors']
        assert (
            result['errors'][0]['status_code']
            == test_case_expected_status_code_map[test_case]
        )
        assert result['errors'][0]['uuid']
