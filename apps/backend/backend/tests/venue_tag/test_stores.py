"""
backend.tests.venue_tag.test_stores
"""

import pytest

from backend.apps.tag.extractors.protocols import ExtractedTagIdsProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_tag.stores.added_venue_tags import AddedVenueTags
from backend.apps.venue_tag.stores.all_venue_tags import AllVenueTags
from backend.apps.venue_tag.stores.protocols import VenueTagsProtocol
from backend.tests.conftest import not_raises
from backend.utils.exceptions import RecordCreatingError


@pytest.mark.asyncio
class TestAllVenueTags:
    @staticmethod
    async def _get_venue_with_tags(conn):
        venue_id = await conn.fetchval_b(
            """
            select  v.venue_id
            from    venue v
            join    venue_tag vt on vt.venue_id = v.venue_id
            join    tag t on t.tag_id = vt.tag_id
            join    tag_translation tt on t.tag_id = tt.tag_id
            where   vt.is_active = true
            order by random()
            limit   1;
            """
        )
        assert venue_id
        return venue_id

    @staticmethod
    async def _get_venue_with_inactive_tags(conn):
        venue_id = await conn.fetchval_b(
            """
            select  v.venue_id
            from    venue v
            join    venue_tag vt on vt.venue_id = v.venue_id
            join    tag t on t.tag_id = vt.tag_id
            join    tag_translation tt on t.tag_id = tt.tag_id
            order by random()
            limit   1;
            """
        )
        assert venue_id

        await conn.execute(
            """
            update  venue_tag vt
            set     is_active = false
            where   vt.venue_id = $1;
            """,
            venue_id,
        )
        return venue_id

    @staticmethod
    async def _get_venue_without_tags(conn):
        venue_id = await conn.fetchval_b(
            """
            select  v.venue_id
            from    venue v
            left join    venue_tag vt on vt.venue_id = v.venue_id
            where   vt.venue_id is null
            order by random()
            limit   1;
            """
        )
        assert venue_id
        return venue_id

    @pytest.mark.parametrize(
        'test_case',
        ['venue_has_tags', 'venue_has_no_tags', 'venue_has_inactive_tags'],
    )
    async def test_all_venue_tags(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        store = AllVenueTags()

        store.input(db_protocol_rollback)
        assert not store.is_active()

        if test_case == 'venue_has_tags':
            venue_id = await self._get_venue_with_tags(conn)
        elif test_case == 'venue_has_inactive_tags':
            venue_id = await self._get_venue_with_inactive_tags(conn)
        else:
            venue_id = await self._get_venue_without_tags(conn)

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert store.is_active()

        result = await store.output()

        assert isinstance(result, VenueTagsProtocol)
        assert bool(result.venue_tags) == (test_case == 'venue_has_tags')


@pytest.mark.asyncio
class TestAddedVenueTags:
    @staticmethod
    async def _get_venue_id(conn, test_case):
        if test_case == 'venue_has_no_tags':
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
        else:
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
            ('venue_already_has_tags', not_raises(Exception)),
            ('venue_has_no_tags', not_raises(Exception)),
            ('no_tag_ids_provided', not_raises(Exception)),
            ('wrong_tag_ids', pytest.raises(RecordCreatingError)),
        ],
    )
    async def test_added_venue_tags(
        self,
        db_protocol_rollback,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = AddedVenueTags()

        venue_id = await self._get_venue_id(conn, test_case)

        store.input(db_protocol_rollback)
        assert not store.is_active()

        extracted_venue_id_protocol = ExtractedVenueIdProtocol(
            venue_id=venue_id
        )
        store.input(extracted_venue_id_protocol)
        assert not store.is_active()

        tags = await conn.fetch(
            """
            select tag_id from tag order by random() limit 2;
            """
        )
        tag_ids = [tag['tag_id'] for tag in tags]

        if test_case == 'wrong_tag_ids':
            tag_ids = [99999]
        elif test_case == 'no_tag_ids_provided':
            tag_ids = []

        extracted_tag_ids_protocol = ExtractedTagIdsProtocol(tag_ids=tag_ids)
        store.input(extracted_tag_ids_protocol)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, VenueTagsProtocol)
            assert bool(result.venue_tags) == (
                test_case != 'no_tag_ids_provided'
            )

            venue_tags = await conn.fetch(
                """
                select  vt.tag_id
                from    venue_tag vt
                join    venue v on v.venue_id = vt.venue_id
                where   v.venue_id = $1;
                """,
                venue_id,
            )

            if test_case == 'no_tag_ids_provided':
                assert not venue_tags

            for tag in venue_tags:
                assert tag['tag_id'] in tag_ids
