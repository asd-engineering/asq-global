"""
backend.tests.space.test_resolvers
"""

import http

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestSpaceResolvers:
    @pytest.mark.parametrize(
        'query,operation,expected,is_valid',
        [
            (
                'query getSpace($space_id: Int!)'
                '{ specific_space(space_id: $space_id){ space_id space_categories { category_id } } }',
                'getSpace',
                (not_raises(TypeError), True),
                # valid space_id
                True,
            ),
            (
                'query getSpace($space_id: Int!){ specific_space(space_id: $space_id){space_id} }',
                'getSpace',
                (pytest.raises(TypeError), False),
                # invalid space_id
                False,
            ),
        ],
    )
    async def test_specific_space(
        self,
        db_connected_protocol,
        query,
        operation,
        expected,
        is_valid,
        ttftt_engine,
        ttftt_engine_context,
    ):
        pool = db_connected_protocol.connection

        async with pool.acquire() as conn:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space"s
                limit   1;
                """
            )
            assert space_id
        variables = {'space_id': space_id} if is_valid else {'space_id': 99999}
        result = await ttftt_engine.execute(
            query,
            variables=variables,
            operation_name=operation,
            context=ttftt_engine_context,
        )
        with expected[0]:
            assert (
                bool(result['data']['specific_space']['space_id'])
                == expected[1]
            )
            assert (
                isinstance(
                    result['data']['specific_space']['space_categories'], list
                )
                == expected[1]
            )


@pytest.mark.asyncio
class TestGetSpacesBySlugResolver(GQLReadingMixin):
    """
    Can randomly fail.
    assert len(spaces) == 5
    """

    GQL_FILE_PATH = 'tests/space/queries/get_spaces_by_slug.gql'

    @pytest.mark.parametrize(
        'valid_slugs',
        [True, False],
    )
    async def test_get_spaces_by_slug(
        self,
        db_protocol_rollback,
        valid_slugs,
        ttftt_engine,
        ttftt_engine_context,
    ):
        conn = db_protocol_rollback.connection

        valid_space_slugs = await conn.fetch(
            """
            select  s.space_url
            from    "space" s
            order by random()
            limit   5;
            """
        )

        variables = {
            'space_slugs': [space['space_url'] for space in valid_space_slugs]
            if valid_slugs
            else []
        }
        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        assert bool(result['data']['get_spaces_by_slug']) == valid_slugs


@pytest.mark.asyncio
class TestGetCollectionSpacesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space/queries/get_collection_spaces.gql'

    async def test_get_collection_spaces(
        self,
        db_protocol_rollback,
        ttftt_engine,
        ttftt_engine_context,
    ):
        conn = db_protocol_rollback.connection

        collection = await conn.fetchrow(
            """
            select  c.collection_id, v.venue_id
            from    collection c
            join    rel_organisation_collection roc on c.collection_id = roc.collection_id
            join    organisation o on roc.organisation_id = o.organisation_id
            join    venue v on o.organisation_id = v.organisation_id
            join    "space" s on v.venue_id = s.venue_id
            where   s.is_active is true
            order by random()
            limit   1;
            """
        )
        assert collection

        variables = {
            'collection_id': collection['collection_id'],
            'venue_id': collection['venue_id'],
        }
        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        assert result['data']['get_collection_spaces']['result']
        assert result['data']['get_collection_spaces']['size']
        assert result['data']['get_collection_spaces']['page']
        assert result['data']['get_collection_spaces']['total_pages']


@pytest.mark.asyncio
class TestGetAllActiveSpacesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space/queries/get_all_active_spaces.gql'

    async def test_get_all_active_spaces_query(
        self,
        db_protocol_rollback,
        ttftt_engine,
        ttftt_engine_context,
        account_protocol,  # conftest fixture
    ):
        account = account_protocol.account
        account.is_admin = True
        ttftt_engine_context['req']['account'] = account

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={},
            context=ttftt_engine_context,
        )

        assert result['data']['get_all_active_spaces']
        for space in result['data']['get_all_active_spaces']:
            assert space['is_active']
            assert not space['is_highlighted']


@pytest.mark.asyncio
class TestGetAllSpacesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/space/queries/get_all_spaces.gql'

    @pytest.mark.parametrize(
        'is_admin',
        [True, False],
    )
    async def test_get_all_spaces_query(
        self,
        db_protocol_rollback,  # conftest fixture
        ttftt_engine,
        ttftt_engine_context,
        account_protocol,  # conftest fixture
        is_admin,
    ):
        account = account_protocol.account
        account.is_admin = is_admin
        ttftt_engine_context['req']['account'] = account

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={},
            context=ttftt_engine_context,
        )

        if is_admin:
            assert not result.get('errors')
            assert result['data']['get_all_spaces']
            for space in result['data']['get_all_spaces']:
                assert space['internal_name']
                assert space['organisation_name']
                assert space['venue']['venue_name']
        else:
            assert not result.get('data')
            assert (
                result['errors'][0]['status_code'] == http.HTTPStatus.FORBIDDEN
            )
