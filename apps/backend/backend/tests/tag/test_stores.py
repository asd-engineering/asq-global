"""
backend.tests.tag.test_stores
"""

import pytest

from backend.apps.tag.stores.all_tags import AllTags
from backend.apps.tag.stores.created_tag import CreatedTag
from backend.apps.tag.stores.protocols import TagsProtocol
from backend.apps.venue_tag.extractors.protocols import (
    ExtractedTagFieldsProtocol,
)
from backend.apps.venue_tag.validators.models import TagFieldsModel
from backend.tests.conftest import truncate_table, not_raises
from backend.utils.exceptions import RecordCreatingError


@pytest.mark.asyncio
class TestAllTags:
    @pytest.mark.parametrize(
        'test_case',
        [
            'has_tags',
            'has_no_tags',
        ],
    )
    async def test_all_tags(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AllTags()

        store.input(db_protocol_rollback)
        assert store.is_active()

        if test_case == 'has_no_tags':
            await truncate_table(conn, 'tag', is_cascade=True)

        result = await store.output()

        assert isinstance(result, TagsProtocol)
        assert bool(result.tags) == (test_case == 'has_tags')

        if test_case == 'has_tags':
            tag = result.tags[0]
            assert tag.tag_id
            assert tag.nl
            assert tag.en
            assert tag.importance


@pytest.mark.asyncio
class TestCreatedTag:
    @staticmethod
    async def _get_venue_without_tags(conn):
        venue_id = await conn.fetchval(
            """
            select      v.venue_id
            from        venue v
            left join   venue_tag vt on vt.venue_id = v.venue_id
            where       vt.venue_id is null
            order       by random()
            limit       1;
            """
        )
        assert venue_id
        return venue_id

    @staticmethod
    async def _get_venue_with_tags(conn):
        venue_id = await conn.fetchval(
            """
            select  v.venue_id
            from    venue v
            join    venue_tag vt on vt.venue_id = v.venue_id
            join    tag t on vt.tag_id = t.tag_id
            join    tag_translation tt on t.tag_id = tt.tag_id
            order   by random()
            limit   1;
            """
        )
        assert venue_id
        return venue_id

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('add_new_tag', not_raises(Exception)),
            ('tag_already_exists', pytest.raises(RecordCreatingError)),
        ],
    )
    async def test_created_new_tag(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = CreatedTag()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        tag_fields = {
            'tag_name_nl': 'unique room',
            'tag_name_en': 'unique room',
            'tag_importance': 10,
        }
        expected_nl_name = tag_fields['tag_name_nl']
        expected_en_name = tag_fields['tag_name_en']
        expected_importance = tag_fields['tag_importance']

        if test_case == 'tag_already_exists':
            tag_fields['tag_name_nl'] = await conn.fetchval(
                """
                select  tt.nl
                from    tag_translation tt
                join    tag t on tt.tag_id = t.tag_id
                limit   1;
                """
            )

        extracted_tag_fields_protocol = ExtractedTagFieldsProtocol(
            tag_fields=TagFieldsModel(**tag_fields)
        )
        store.input(extracted_tag_fields_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, TagsProtocol)
            assert len(result.tags) == 1
            assert result.tags[0].tag_id
            assert result.tags[0].nl == expected_nl_name.title()
            assert result.tags[0].en == expected_en_name.title()
            assert result.tags[0].importance == expected_importance
