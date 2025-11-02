"""
backend.tests.database.test_general_database_functions
"""

import urllib.parse

import pytest


@pytest.mark.asyncio
class TestEncodeUriFunction:
    @staticmethod
    async def _get_random_venue_name(conn, test_case):
        if test_case == 'string_has_spaces':
            return await conn.fetchval(
                """
                select  v.venue_name
                from    venue v
                where   v.venue_name like '% %' -- venue name has no spaces in the name
                order by random()
                limit   1;
                """
            )
        else:
            return await conn.fetchval(
                """
                select  v.venue_name
                from    venue v
                where   v.venue_name not like '% %' -- venue name has no spaces
                order by random()
                limit   1;
                """
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'string_has_no_spaces',
            'string_has_spaces',
        ],
    )
    async def test_encode_uri(
        self,
        db_connected_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_connected_protocol.connection

        venue_name = await self._get_random_venue_name(conn, test_case)

        python_encoded_venue_name = urllib.parse.quote_plus(
            venue_name, safe='~@#$&()*!+=:;,.?/\\' ''
        )
        database_encoded_venue_name = await conn.fetchval(
            """
            select  encode_uri($1);
            """,
            venue_name,
        )
        assert python_encoded_venue_name == database_encoded_venue_name
        assert (venue_name == database_encoded_venue_name) == (
            test_case == 'string_has_no_spaces'
        )
