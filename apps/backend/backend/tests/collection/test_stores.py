"""
backend.tests.collection.test_stores
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.account.models import AccountModel
from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.stores.created_collection import CreatedCollection
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection.stores.specific_collection import (
    SpecificCollectionBySlug,
    SpecificCollectionByOrganisationId,
    SpecificUserOrganisationCollection,
)
from backend.apps.collection.stores.updated_collection import UpdatedCollection
from backend.apps.collection.validators.models import CollectionInputModel
from backend.apps.organisation.extractors.protocols import (
    ExtractedOrganisationIdProtocol,
)
from backend.apps.slug.extractors.protocols import ExtractedSlugLevelsProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError, ConflictStateError


@pytest.mark.asyncio
class TestSpecificCollectionBySlug:
    @staticmethod
    async def _get_extracted_slug_levels_protocol(conn, test_case):
        slug = '/some_slug'

        if test_case == 'valid_slug':
            await conn.execute(
                """
                update collection set has_public_page = true;
                """
            )

            slug = await conn.fetchval(
                """
                select  c.slug
                from    collection c
                join    image i on i.entity_type = 'ORGANISATION'::imageentitytypes and i.entity_id = c.collection_id
                where   c.has_public_page is true
                order by random()
                limit   1;
                """
            )
            assert slug
        return ExtractedSlugLevelsProtocol(slug_fields={'slug': slug})

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('valid_slug', not_raises(Exception)),
            ('invalid_slug', pytest.raises(NotFoundError)),
        ],
    )
    async def test_specific_collection_by_slug(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = SpecificCollectionBySlug()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.NL
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_slug_levels = await self._get_extracted_slug_levels_protocol(
            conn, test_case
        )
        store.input(extracted_slug_levels)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, CollectionProtocol)
            assert result.collection

            # check collection has slug and hash
            assert result.collection.slug
            assert await conn.fetchval(
                """
                select collection_hash from collection where collection_id = $1;
                """,
                result.collection.collection_id,
            )


@pytest.mark.asyncio
class TestSpecificCollectionByOrganisationId:
    @staticmethod
    async def _get_extracted_organisation_id_protocol(conn, test_case):
        organisation_id = 999999

        if test_case in ('valid_id', 'english_version'):
            organisation_id = await conn.fetchval(
                """
                select  o.organisation_id
                from    organisation o
                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                join    collection c on roc.collection_id = c.collection_id
                order by random()
                limit   1;
                """
            )
            assert organisation_id
        return ExtractedOrganisationIdProtocol(organisation_id=organisation_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_id',
            'invalid_id',
            'english_version',
        ],
    )
    async def test_specific_collection_by_organisation_id(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        store = SpecificCollectionByOrganisationId()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        locale = (
            LocaleType.NL if test_case != 'english_version' else LocaleType.EN
        )
        extracted_locale_protocol = ExtractedLocaleProtocol(locale=locale)
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_organisation_id_protocol = (
            await self._get_extracted_organisation_id_protocol(conn, test_case)
        )
        store.input(extracted_organisation_id_protocol)
        assert store.is_active()

        promo_text = ''
        if test_case == 'english_version':
            organisation_id = (
                extracted_organisation_id_protocol.organisation_id
            )
            # set English promo text
            promo_text = 'Test promo text in English'
            await conn.execute(
                """
                update  collection c
                set     promo_text = jsonb_set(c.promo_text, '{en}', to_json($1::text)::jsonb)::jsonb
                from    rel_organisation_collection roc
                join    organisation o on roc.organisation_id = o.organisation_id
                where   o.organisation_id = $2;
                """,
                promo_text,
                organisation_id,
            )

        result = await store.output()
        assert isinstance(result, CollectionProtocol)

        if test_case != 'invalid_id':
            assert result.collection

            # check organisation has slug and hash
            assert result.collection.slug
            assert await conn.fetchval(
                """
                select collection_hash from collection where collection_id = $1;
                """,
                result.collection.collection_id,
            )

            # check the returned details are localized
            assert (result.collection.promo_text == promo_text) == (
                test_case == 'english_version'
            )

        else:
            assert not result.collection


@pytest.mark.asyncio
class TestSpecificUserOrganisationCollection:
    @staticmethod
    async def _get_account(conn, test_case):
        account = None

        if test_case in ('user_valid_vendor', 'user_valid_team_member'):
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    "role" r on aor.role_id = r.role_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
                join    collection c on roc.collection_id = c.collection_id
                where   r.role_type = 'OWNER'::roletype
                order by random()
                limit   1;
                """
            )
            if test_case == 'user_valid_team_member':
                await conn.execute(
                    """
                    update  account_organisation_role aor
                    set     role_id = 2
                    where   aor.account_id = $1;
                    """,
                    account['account_id'],
                )
        elif test_case == 'user_not_vendor':
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                order by random()
                limit   1;
                """
            )
        return AccountModel(**account)

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_valid_vendor',
            'user_valid_team_member',
            'user_not_vendor',
        ],
    )
    async def test_specific_user_organisation_collection(
        self,
        db_protocol_rollback,
        test_case,
    ):
        conn = db_protocol_rollback.connection
        req = make_mocked_request('POST', '/')
        req['account'] = await self._get_account(conn, test_case)

        store = SpecificUserOrganisationCollection(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.NL
        )
        store.input(extracted_locale_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CollectionProtocol)
        assert bool(result.collection) == (test_case != 'user_not_vendor')


@pytest.mark.asyncio
class TestUpdatedCollection:
    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_update',
            'website_empty',
        ],
    )
    async def test_updated_collection(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = UpdatedCollection(request=mocked_aiohttp_request)

        collection = await conn.fetchrow(
            """
            select  c.*
            from    collection c
            order by random()
            limit   1;
            """
        )
        assert collection
        collection_id = collection['collection_id']

        store.input(db_protocol_rollback)
        assert not store.is_active()

        new_name = 'Test'
        about_us = 'Test about us'
        promo_text = None
        website = (
            'http://test.asq.global/' if test_case != 'website_empty' else None
        )
        extracted_collection_fields_protocol = (
            ExtractedCollectionFieldsProtocol(
                CollectionInputModel.model_validate(
                    {
                        'name': new_name,
                        'website': website,
                        'about_us': about_us,
                        'promo_text': promo_text,
                        'image_id': 1,
                        'collection_id': collection_id,
                        'has_public_page': True,
                    }
                )
            )
        )
        store.input(extracted_collection_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CollectionProtocol)
        assert result.collection.about_us == about_us
        assert result.collection.promo_text == collection['promo_text']['nl']
        assert result.collection.website == website
        assert result.collection.collection_name == new_name


@pytest.mark.asyncio
class TestCreatedCollection:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('can_create_collection', not_raises(Exception)),
            (
                'can_create_collection_if_already_exists',
                pytest.raises(ConflictStateError),
            ),
        ],
    )
    async def test_created_collection(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
        mocked_aiohttp_request,  # conftest fixture
        get_vendor,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        req = mocked_aiohttp_request
        req['account'] = get_vendor
        store = CreatedCollection(request=req)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        name = 'Test'
        about_us = 'Test about us'
        promo_text = 'Hey'
        website = (
            'http://test.asq.global/' if test_case != 'website_empty' else None
        )
        extracted_collection_fields_protocol = (
            ExtractedCollectionFieldsProtocol(
                CollectionInputModel.model_validate(
                    {
                        'name': name,
                        'website': website,
                        'about_us': about_us,
                        'promo_text': promo_text,
                        'image_id': 1,
                        'collection_id': 0
                        if test_case
                        != 'can_create_collection_if_already_exists'
                        else 1,
                        'has_public_page': False,
                    }
                )
            )
        )
        store.input(extracted_collection_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, CollectionProtocol)
            assert result.collection.about_us == about_us
            assert result.collection.promo_text == promo_text
            assert result.collection.website == website
            assert result.collection.collection_name == name
            assert not result.collection.has_public_page
            assert result.collection.collection_id

            assert await conn.fetchval(
                """
                select * from rel_organisation_collection where collection_id = $1 and organisation_id = $2;
                """,
                result.collection.collection_id,
                get_vendor.organisation_id,
            )
