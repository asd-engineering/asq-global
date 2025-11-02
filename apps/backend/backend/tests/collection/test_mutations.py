"""
backend.tests.collection.test_mutations
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestUpdateCollectionMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/collection/queries/update_collection.gql'

    @staticmethod
    async def _get_account(conn, test_case):
        if test_case != 'has_no_access_to_collection':
            account = await conn.fetchrow(
                """
                select	a.*, o.organisation_id
                from	account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                join    collection c on roc.collection_id = c.collection_id
                where   c.collection_id <> 1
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
        'test_case',
        [
            'happy_path',
            'no_social_media_provided',
            'no_organisation_image_provided',
            'has_no_access_to_collection',
            'has_no_public_page',
        ],
    )
    async def test_update_collection(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req
        account = await self._get_account(conn, test_case)
        req['account'] = account
        organisation_id = (
            account.organisation_id
            if test_case != 'has_no_access_to_collection'
            else 999999
        )
        collection_id = await conn.fetchval(
            """
            select  c.collection_id
            from    collection c
            join    rel_organisation_collection roc on c.collection_id = roc.collection_id
            join    organisation o on roc.organisation_id = o.organisation_id
            where   o.organisation_id = $1;
            """,
            organisation_id,
        )

        image_id = await conn.fetchval(
            """
            select  i.image_id
            from    image i
            where   i.entity_type = 'ORGANISATION'::imageentitytypes
            order   by random()
            limit   1;
            """
        )
        assert image_id
        promo_text = 'New mutated promo text'
        website = 'http://test.asq.global/'
        facebook = 'http://www.facebook.com'
        x = 'http://www.twitter.com'

        variables = {
            'input': {
                'collection_id': collection_id or 1,
                'promo_text': promo_text,
                'website': website,
                'social_media': [
                    {
                        'social_media_id': 1,
                        'social_media_link': facebook,
                    },
                    {
                        'social_media_id': 2,
                        'social_media_link': x,
                    },
                ]
                if test_case != 'no_social_media_provided'
                else [],
                'has_public_page': test_case != 'has_no_public_page',
            }
        }

        if test_case != 'no_organisation_image_provided':
            variables['input']['image_id'] = image_id

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        if test_case == 'no_organisation_image_provided':
            assert result['errors']
            assert result['errors'][0]['status_code'] == 400
            assert result['errors'][0]['key'] == 'collection_logo.missing'
        elif test_case == 'has_no_access_to_collection':
            assert result['errors']
            assert result['errors'][0]['status_code'] == 403
        else:
            assert not result.get('errors')
            assert result['data']['update_collection']
            collection = result['data']['update_collection']
            assert bool(collection['has_public_page']) == (
                test_case != 'has_no_public_page'
            )
            assert collection['website'] == website
            assert collection['promo_text'] == promo_text
            assert collection['logo']

            collection_social_media = await conn.fetch(
                """
                select * from rel_collection_social_media where collection_id = $1;
                """,
                collection_id,
            )

            assert bool(collection_social_media) == (
                test_case != 'no_social_media_provided'
            )


@pytest.mark.asyncio
class TestCreateCollectionMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/collection/queries/create_collection.gql'

    async def test_update_collection(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        get_vendor,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        req = ttftt_engine_context['req']
        ttftt_engine_context['req'] = req
        req['account'] = get_vendor
        image_id = await conn.fetchval(
            """
            select  i.image_id
            from    image i
            where   i.entity_type = 'ORGANISATION'::imageentitytypes
            order   by random()
            limit   1;
            """
        )
        assert image_id
        name = 'Name'
        promo_text = 'New promo text'
        website = 'http://test.asq.global/'
        facebook = 'http://www.facebook.com'
        x = 'http://www.twitter.com'

        variables = {
            'input': {
                'collection_id': 0,
                'name': name,
                'promo_text': promo_text,
                'website': website,
                'social_media': [
                    {
                        'social_media_id': 1,
                        'social_media_link': facebook,
                    },
                    {
                        'social_media_id': 2,
                        'social_media_link': x,
                    },
                ],
                'has_public_page': False,
                'image_id': image_id,
            }
        }

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables=variables,
            context=ttftt_engine_context,
        )
        assert not result.get('errors')
        assert result['data']['create_collection']
        collection = result['data']['create_collection']
        assert collection['collection_id']
        assert collection['website'] == website
        assert not collection['has_public_page']
        assert collection['promo_text'] == promo_text
        assert collection['collection_name'] == name

        assert await conn.fetch(
            """
            select * from rel_collection_social_media where collection_id = $1;
            """,
            collection['collection_id'],
        )

        assert (
            await conn.fetchval(
                """
            select  i.image_id
            from    image i
            where   i.entity_type = 'ORGANISATION'::imageentitytypes
            and     i.entity_id = $1
            limit   1;
            """,
                collection['collection_id'],
            )
            == image_id
        )
