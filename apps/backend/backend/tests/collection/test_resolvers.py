"""
backend.tests.collection.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetCollectionQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/collection/queries/get_collection.gql'

    @staticmethod
    async def _get_slug(db_connected_protocol, has_public_page):
        async with db_connected_protocol.connection.acquire() as conn:
            slug = await conn.fetchval(
                """
                select	c.slug
                from	collection c
                join    rel_organisation_collection roc on c.collection_id = roc.collection_id
                join    organisation o on roc.organisation_id = o.organisation_id
                join    venue v on o.organisation_id = v.organisation_id
                join    image i on i.entity_id = c.collection_id and i.entity_type = 'ORGANISATION'::imageentitytypes
                where   v.is_active = true
                order   by random()
                limit	1;
                """
            )
            assert slug

            await conn.execute(
                """
                update  collection c
                set     has_public_page = $2::boolean
                where   c.slug = $1;
                """,
                slug,
                has_public_page,
            )
        return slug

    @pytest.mark.parametrize(
        'has_public_page',
        [True, False],
    )
    async def test_get_collection(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        has_public_page,
    ):
        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req

        slug = await self._get_slug(db_connected_protocol, has_public_page)
        variables = {'slug': slug}

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )

        if has_public_page:
            collection = result['data']['get_collection']
            assert collection['logo']
            assert collection['slug'] == slug
            assert collection['venues']
            assert collection['venues'][0]['spaces_count'] is not None
            assert collection['has_public_page']
        else:
            assert not result['data']
            assert result['errors']


@pytest.mark.asyncio
class TestGetUserOrganisationCollectionQuery(GQLReadingMixin):
    GQL_FILE_PATH = (
        'tests/collection/queries/get_user_organisation_collection.gql'
    )

    @staticmethod
    async def _get_account(conn, is_vendor):
        if is_vendor:
            account = await conn.fetchrow(
                """
                select	a.*, c.collection_id
                from	account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                join    collection c on roc.collection_id = c.collection_id
                order by random()
                limit	1
                """
            )
        else:
            account = await conn.fetchrow(
                """
                select      a.*
                from        account a
                left join   account_organisation_role aor on a.account_id = aor.account_id
                where       aor.account_id is null
                order       by random()
                limit       1;
                """
            )
        assert account
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'is_owner',
        [
            True,
            False,
        ],
    )
    async def test_get_user_organisation_collection_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        is_owner,
    ):
        conn = db_protocol_rollback.connection

        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req
        req['account'] = await self._get_account(conn, is_owner)

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        if is_owner:
            assert result['data']['get_user_organisation_collection'][
                'collection_id'
            ]
            assert result['data']['get_user_organisation_collection'][
                'collection_name'
            ]
            assert result['data']['get_user_organisation_collection']['logo']
        else:
            assert not result['data']
            assert result['errors']
