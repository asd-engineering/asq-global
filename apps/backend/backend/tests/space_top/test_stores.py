"""
backend.tests.space_top.test_stores
"""

import pytest

from backend.apps.space.stores.protocols import SpacesProtocol
from backend.apps.space_top.extractors.protocols import (
    ExtractedSpaceTopUpdateFieldsProtocol,
)
from backend.apps.space_top.stores.all_top_spaces import AllTopSpaces
from backend.apps.space_top.stores.edited_top_spaces import EditedTopSpaces
from backend.tests.conftest import not_raises, truncate_table
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestAllTopSpaces:
    async def test_all_top_spaces(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        await truncate_table(conn, 'space_top')

        store = AllTopSpaces(request=mocked_aiohttp_request)

        store.input(db_protocol_rollback)
        assert store.is_active()

        # add 4 top spaces
        await conn.execute(
            """
            insert into space_top(space_id, rank)
            select  s.space_id
            ,       row_number() over (order by random()) - 1 as rank
            from    "space" s
            where   s.is_active is true
            order   by random()
            limit   4;
            """
        )

        result = await store.output()

        assert isinstance(result, SpacesProtocol)
        for i, space in enumerate(result.spaces):
            space_id = space.space_id
            assert (
                await conn.fetchval(
                    """
                select  rank
                from    space_top
                where   space_id = $1
                """,
                    space_id,
                )
                == i
            )


@pytest.mark.asyncio
class TestEditedTopSpaces:
    @staticmethod
    async def _get_extracted_space_top_update_fields_protocol(conn, test_case):
        update_list = []

        if test_case in ('new_space_top_inserted', 'invalid_space_id'):
            space_ids = await conn.fetch(
                """
                select  s.space_id
                from    "space" s
                left join space_top st on s.space_id = st.space_id
                where   s.is_active is true
                and     st.space_id is null
                order   by random()
                limit   2;
                """
            )
            assert space_ids

            update_list.extend(
                {
                    'space_id': space_id['space_id'],
                    'rank': i,
                }
                for i, space_id in enumerate(space_ids)
            )

            if test_case == 'invalid_space_id':
                update_list[0]['space_id'] = 99999999

        return ExtractedSpaceTopUpdateFieldsProtocol(
            update_fields=update_list,
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('new_space_top_inserted', not_raises(Exception)),
            ('empty_list', not_raises(Exception)),
            ('invalid_space_id', pytest.raises(NotFoundError)),
        ],
    )
    async def test_edited_top_spaces(
        self,
        db_protocol_rollback,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        test_case,
        expected_error,
    ):
        conn = db_protocol_rollback.connection

        store = EditedTopSpaces(request=mocked_aiohttp_request)

        extracted_space_top_update_fields_protocol = (
            await self._get_extracted_space_top_update_fields_protocol(
                conn, test_case
            )
        )
        store.input(extracted_space_top_update_fields_protocol)
        assert not store.is_active()

        store.input(db_protocol_rollback)
        assert store.is_active()

        with expected_error:
            result = await store.output()
            assert isinstance(result, SpacesProtocol)
            if test_case == 'empty_list':
                assert not result.spaces
            else:
                assert len(result.spaces) == 2
                for space in result.spaces:
                    assert space.is_highlighted

                space_tops = await conn.fetch(
                    """
                    select * from space_top;
                    """
                )
                assert len(space_tops) == 2

                for space_top in space_tops:
                    assert space_top['space_id'] in (
                        space.space_id for space in result.spaces
                    )
