"""
backend.tests.collection_social_media.test_stores
"""

import pytest

from backend.apps.collection.extractors.protocols import (
    ExtractedCollectionIdProtocol,
    ExtractedCollectionFieldsProtocol,
)
from backend.apps.collection.models import CollectionModel
from backend.apps.collection.stores.protocols import CollectionProtocol
from backend.apps.collection.validators.models import CollectionInputModel
from backend.apps.collection_social_media.stores.all_social_media import (
    AllCollectionSocialMedia,
)
from backend.apps.collection_social_media.stores.created_social_media import (
    CreatedSocialMedia,
)
from backend.apps.collection_social_media.stores.deleted_social_media import (
    DeletedSocialMedia,
)
from backend.apps.collection_social_media.stores.protocols import (
    AllCollectionSocialMediaProtocol,
)
from backend.apps.collection_social_media.stores.updated_social_media import (
    UpdatedSocialMedia,
)
from backend.apps.social_media.validators.models import SocialMediaInputModel
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestAllCollectionSocialMedia:
    @staticmethod
    async def _get_extracted_collection_id_protocol(conn, test_case):
        collection_id = await conn.fetchval(
            """
            select  c.collection_id
            from    collection c
            join    rel_collection_social_media rcsm on c.collection_id = rcsm.collection_id
            join    social_media sm on rcsm.social_media_id = sm.social_media_id
            join    social_media_label sml on sm.social_media_id = sml.social_media_id
            order by random()
            limit   1;
            """
        )

        if test_case == 'has_no_social_media':
            await conn.fetchval(
                """
                delete from rel_collection_social_media where collection_id = $1;
                """,
                collection_id,
            )
        assert collection_id
        return ExtractedCollectionIdProtocol(collection_id=collection_id)

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_social_media',
            'has_no_social_media',
        ],
    )
    async def test_all_organisation_social_media(
        self, db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        store = AllCollectionSocialMedia()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_collection_id_protocol = (
            await self._get_extracted_collection_id_protocol(conn, test_case)
        )
        store.input(extracted_collection_id_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AllCollectionSocialMediaProtocol)
        assert bool(result.social_media) == (test_case == 'has_social_media')


@pytest.mark.asyncio
class TestUpdatedSocialMedia:
    @staticmethod
    def _get_extracted_collection_fields_protocol(test_case, collection_id):
        social_media = [
            SocialMediaInputModel.model_validate(
                {
                    'social_media_id': 1,
                    'social_media_link': 'https://www.facebook.com',
                }
            ),
            SocialMediaInputModel.model_validate(
                {
                    'social_media_id': 2
                    if test_case != 'wrong_fk'
                    else 999999,
                    'social_media_link': 'https://www.twitter.com',
                }
            ),
        ]

        return ExtractedCollectionFieldsProtocol(
            CollectionInputModel.model_validate(
                {
                    'collection_id': collection_id,
                    'image_id': 1,
                    'social_media': social_media,
                    'has_public_page': True,
                }
            )
        )

    @staticmethod
    async def _get_collection_protocol(conn, test_case):
        collection = await conn.fetchrow(
            """
            select  c.collection_id
            ,       c.collection_hash
            ,       c.collection_name
            ,       c.website
            ,       c.slug
            ,       c.has_public_page
            ,       c.promo_text -> 'nl' as promo_text
            ,       c.about_us -> 'nl' as about_us
            from    collection c
            join    rel_collection_social_media rcsm on c.collection_id = rcsm.collection_id
            join    social_media sm on rcsm.social_media_id = sm.social_media_id
            where   sm.social_media_name = 'facebook'
            order   by random()
            limit   1;
            """
        )

        if test_case in ('collection_has_no_media', 'wrong_fk'):
            await conn.execute(
                """
                delete from rel_collection_social_media where collection_id = $1;
                """,
                collection['collection_id'],
            )

        return CollectionProtocol(collection=CollectionModel(**collection))

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('collection_has_no_media', not_raises(Exception)),
            ('collection_has_media', not_raises(Exception)),
            ('wrong_fk', pytest.raises(NotFoundError)),
        ],
    )
    async def test_updated_social_media(
        self, db_protocol_rollback, test_case, expected_error
    ):
        conn = db_protocol_rollback.connection

        store = UpdatedSocialMedia()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        collection_protocol = await self._get_collection_protocol(
            conn, test_case
        )
        store.input(collection_protocol)
        assert not store.is_active()
        collection_id = collection_protocol.collection.collection_id

        extracted_collection_fields_protocol = (
            self._get_extracted_collection_fields_protocol(
                test_case, collection_id
            )
        )
        store.input(extracted_collection_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AllCollectionSocialMediaProtocol)
            assert 'https://www.facebook.com/' in [
                social_media.social_media_link
                for social_media in result.social_media
            ]
            assert 'https://www.twitter.com/' in [
                social_media.social_media_link
                for social_media in result.social_media
            ]


@pytest.mark.asyncio
class TestCreatedSocialMedia:
    @staticmethod
    def _get_extracted_collection_fields_protocol(test_case, collection_id):
        if test_case == 'no_social_media_provided':
            social_media = []
        else:
            social_media = [
                SocialMediaInputModel.model_validate(
                    {
                        'social_media_id': 1,
                        'social_media_link': 'https://www.facebook.com',
                    }
                ),
                SocialMediaInputModel.model_validate(
                    {
                        'social_media_id': 2,
                        'social_media_link': 'https://www.twitter.com',
                    }
                ),
            ]

        return ExtractedCollectionFieldsProtocol(
            CollectionInputModel.model_validate(
                {
                    'collection_id': collection_id,
                    'image_id': 1,
                    'social_media': social_media,
                    'has_public_page': True,
                }
            )
        )

    @staticmethod
    async def _get_collection_protocol(conn, test_case):
        if test_case == 'no_collection_id':
            return CollectionProtocol(collection=None)

        collection = await conn.fetchrow(
            """
            select  c.collection_id
            ,       c.collection_name
            ,       c.collection_hash
            ,       c.slug
            ,       c.website
            ,       c.has_public_page
            ,       c.promo_text -> 'nl' as promo_text
            ,       c.about_us -> 'nl' as about_us
            from    collection c
            join    rel_collection_social_media rcsm on c.collection_id = rcsm.collection_id
            join    social_media sm on rcsm.social_media_id = sm.social_media_id
            where   sm.social_media_name = 'facebook'
            order   by random()
            limit   1;
            """
        )
        collection = CollectionModel(**collection)

        if test_case == 'invalid_collection_id':
            collection.collection_id = 999999

        return CollectionProtocol(collection=collection)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('no_social_media_provided', not_raises(Exception)),
            ('collection_has_media', not_raises(Exception)),
            ('no_collection_id', not_raises(Exception)),
            ('invalid_collection_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_created_social_media(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = CreatedSocialMedia()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        collection_protocol = await self._get_collection_protocol(
            conn, test_case
        )
        store.input(collection_protocol)
        assert not store.is_active()
        collection_id = (
            collection_protocol.collection.collection_id
            if (collection_protocol.collection)
            else 1
        )

        extracted_collection_fields_protocol = (
            self._get_extracted_collection_fields_protocol(
                test_case, collection_id
            )
        )
        store.input(extracted_collection_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, AllCollectionSocialMediaProtocol)
            assert bool(result.social_media) == (
                test_case == 'collection_has_media'
            )

            if test_case == 'collection_has_media':
                assert 'https://www.facebook.com/' in [
                    social_media.social_media_link
                    for social_media in result.social_media
                ]
                assert 'https://www.twitter.com/' in [
                    social_media.social_media_link
                    for social_media in result.social_media
                ]


@pytest.mark.asyncio
class TestDeletedSocialMedia:
    @staticmethod
    def _get_extracted_collection_fields_protocol(test_case, collection_id):
        social_media = [
            SocialMediaInputModel.model_validate(
                {
                    'social_media_id': 1,
                    'social_media_link': 'https://www.facebook.com',
                }
            ),
        ]

        if test_case == 'has_no_social_media_provided':
            social_media = []

        return ExtractedCollectionFieldsProtocol(
            CollectionInputModel.model_validate(
                {
                    'collection_id': collection_id,
                    'image_id': 1,
                    'social_media': social_media,
                    'has_public_page': True,
                }
            )
        )

    @staticmethod
    async def _get_collection_protocol(conn):
        collection = await conn.fetchrow(
            """
            select  c.collection_id
            ,       c.slug
            ,       c.collection_hash
            ,       c.promo_text -> 'nl' as promo_text
            ,       c.website
            ,       c.collection_name
            ,       c.has_public_page
            ,       c.about_us -> 'nl' as about_us
            from    collection c
            join    rel_collection_social_media rcsm on c.collection_id = rcsm.collection_id
            join    social_media sm on rcsm.social_media_id = sm.social_media_id
            order   by random()
            limit   1;
            """
        )
        return CollectionProtocol(collection=CollectionModel(**collection))

    @pytest.mark.parametrize(
        'test_case',
        [
            'has_social_media_provided',
            'has_no_social_media_provided',
        ],
    )
    async def test_deleted_social_media(self, db_protocol_rollback, test_case):
        conn = db_protocol_rollback.connection

        store = DeletedSocialMedia()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        collection_protocol = await self._get_collection_protocol(conn)
        store.input(collection_protocol)
        assert not store.is_active()
        collection_id = collection_protocol.collection.collection_id

        extracted_collection_fields_protocol = (
            self._get_extracted_collection_fields_protocol(
                test_case, collection_id
            )
        )
        store.input(extracted_collection_fields_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, AllCollectionSocialMediaProtocol)

        collection_social_media = await conn.fetch(
            """
            select * from rel_collection_social_media where collection_id = $1;
            """,
            collection_id,
        )

        assert bool(collection_social_media) == (
            test_case == 'has_social_media_provided'
        )
