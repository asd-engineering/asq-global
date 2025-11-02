"""
backend.tests.base.test_mixins
"""

import json

import pytest

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.category.models import CategoryModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.venue.stores.protocols import VenueProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import SQLLoadingError


@pytest.mark.asyncio
class TestSQLReadingMixin:
    @staticmethod
    def _get_method(test_case):
        method = 'fetch_b'

        if test_case == 'has_invalid_method':
            method = 'invalid_method'
        return method

    @staticmethod
    def _get_sql_file_path(test_case):
        sql_file_path = 'apps/space_top/queries/all_top_spaces.sql'
        return sql_file_path

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('has_no_sql_file_path', pytest.raises(SQLLoadingError)),
            ('has_invalid_method', pytest.raises(SQLLoadingError)),
            ('has_no_db_connected_input', pytest.raises(SQLLoadingError)),
            ('has_no_connection', pytest.raises(SQLLoadingError)),
            ('can_query_database', not_raises(Exception)),
        ],
    )
    async def test_sql_reading_mixin(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        mixin = SQLReadingMixin()
        mixin.SQL_FILE_PATH = self._get_sql_file_path(test_case)

        if test_case != 'has_no_db_connected_input':
            mixin._db_connected = db_protocol_rollback
        if test_case == 'has_no_connection':
            mixin._db_connected = VenueProtocol(venue=None)

        method = self._get_method(test_case)

        if test_case == 'has_no_sql_file_path':
            mixin.SQL_FILE_PATH = None

        query_variables = {
            'account_id': 1,
        }

        with expected_error:
            result = await mixin.run_query(method=method, **query_variables)
            assert result


@pytest.mark.asyncio
class TestCacheMixin:
    @pytest.mark.parametrize(
        'test_case',
        [
            'has_no_cache',
            'has_no_key',
            'has_no_target',
            'not_valid_target_type',
            'can_get_cached_result',
        ],
    )
    async def test_cache_mixin(
        self,
        test_case,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        mixin = CacheMixin()
        key = 'test_key'
        ttl = 10
        cache = mocked_aiohttp_request.app['redis']
        target = await db_protocol_rollback.connection.fetch(
            """
            select * from category;
            """
        )
        assert target

        if test_case != 'not_valid_target_type':
            target = [CategoryModel(**el).model_dump() for el in target]

        if test_case == 'has_no_cache':
            cache = None
        if test_case == 'has_no_key':
            key = None
        if test_case == 'has_no_target':
            target = None

        await mixin.cache_result(cache=cache, key=key, target=target, ttl=ttl)

        result = await mixin.get_cached_result(cache=cache, key=key)

        if test_case == 'can_get_cached_result':
            assert result == json.loads(
                json.dumps([dict(el) for el in target])
            )
        else:
            assert not result

        # invalidate cache
        await mixin.invalidate_cache(cache=cache, key_pattern='test_key*')
        result = await mixin.get_cached_result(cache=cache, key=key)
        assert not result
