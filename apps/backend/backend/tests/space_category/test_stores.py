"""
backend.tests.space_category.test_stores
"""

import pytest

from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_category.stores.bulk_created_space_categories import (
    BulkCreatedSpaceCategories,
)
from backend.apps.space_category.stores.all_space_categories import (
    AllSpaceCategories,
)
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.apps.space_category.validators.models import (
    SpaceCategoryInputModel,
)
from backend.apps.space_category.validators.protocols import (
    ValidSpaceCategoriesFieldsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest, NotFoundError


SPACE_CATEGORIES_INPUT = [
    {'category_id': 1, 'has_mandatory': True},
    {'category_id': 2, 'has_mandatory': False},
]


@pytest.mark.asyncio
class TestBulkCreatedSpaceCategories:
    @staticmethod
    def _get_valid_space_categories_fields_protocol(has_valid_fields):
        fields = SPACE_CATEGORIES_INPUT.copy()

        if not has_valid_fields:
            fields[0]['category_id'] = 999999
        return ValidSpaceCategoriesFieldsProtocol(
            space_category_fields=[
                SpaceCategoryInputModel(**field) for field in fields
            ]
        )

    @staticmethod
    async def _get_space_id(db_protocol_rollback):
        conn = db_protocol_rollback.connection
        space_id = await conn.fetchval(
            """
            select space_id from "space" order by random() limit 1;
            """
        )
        assert space_id
        return space_id

    @pytest.mark.parametrize(
        'is_fake_space_id,has_valid_fields,expected_error',
        [
            # All valid
            (False, True, not_raises(JsonBadRequest)),
            # Space ID is not valid
            (True, True, pytest.raises(JsonBadRequest)),
            # Category ID is not valid
            (False, False, pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_bulk_created_space_categories(
        self,
        db_protocol_rollback,
        is_fake_space_id,
        has_valid_fields,
        expected_error,
    ):
        store = BulkCreatedSpaceCategories()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        valid_space_categories_fields_protocol = (
            self._get_valid_space_categories_fields_protocol(has_valid_fields)
        )
        store.input(valid_space_categories_fields_protocol)
        assert not store.is_active()

        space_id = (
            999999
            if is_fake_space_id
            else await self._get_space_id(db_protocol_rollback)
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceCategoriesProtocol)
            assert result.space_categories

            # this is because of deferred FK check enabled
            if result.space_categories[0].space_id == 999999:
                raise JsonBadRequest(entity='space_category')


@pytest.mark.asyncio
class TestAllSpaceCategories:
    @staticmethod
    async def _get_space_id(db_connected_protocol, has_categories):
        conn = db_connected_protocol.connection

        if has_categories:
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    space_category sc on s.space_id = sc.space_id
                order by random()
                limit   1;
                """
            )
        else:
            space_id = await conn.fetchval(
                """
                with _selected_space_id as (
                    select  s.space_id
                    from    "space" s
                    join    space_category sc on s.space_id = sc.space_id
                    order by random()
                    limit   1
                ),
                _deleted_categories as (
                    delete from space_category where space_id = (select space_id from _selected_space_id)
                )
                select space_id from _selected_space_id;
                """
            )
        assert space_id
        return space_id

    @pytest.mark.parametrize(
        'is_fake,has_categories,expected_error',
        [
            # Valid space_id with categories
            (False, True, not_raises(NotFoundError)),
            # Valid space ID without categories
            (False, False, not_raises(NotFoundError)),
            # Invalid space ID
            (True, False, pytest.raises(NotFoundError)),
        ],
    )
    async def test_all_space_categories(
        self, db_protocol_rollback, is_fake, has_categories, expected_error
    ):
        store = AllSpaceCategories()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        space_id = (
            999999
            if is_fake
            else await self._get_space_id(db_protocol_rollback, has_categories)
        )

        extracted_space_id_protocol = ExtractedSpaceIdProtocol(
            space_id=space_id
        )
        store.input(extracted_space_id_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpaceCategoriesProtocol)
            assert bool(result.space_categories) == has_categories
