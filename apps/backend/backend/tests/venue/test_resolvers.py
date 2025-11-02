"""
backend.tests.venue.test_resolvers
"""

import datetime

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import not_raises


@pytest.mark.asyncio
class TestVenueResolvers(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/venue/queries/specific_venue.gql'

    @staticmethod
    async def _get_venue_id(conn):
        venue_id = await conn.fetchval(
            """
            select   v.venue_id
            from     venue v
            join     image i on v.venue_id = i.entity_id and i.entity_type = 'VENUE'::imageentitytypes
            join     geo g on v.geo_id = g.geo_id
            join     working_time wt on v.venue_id = wt.venue_id
            join     organisation o on v.organisation_id = o.organisation_id
            join     rel_organisation_collection roc on o.organisation_id = roc.organisation_id
            join     collection c on roc.collection_id = c.collection_id
            where    g.street is not null
            and      g.street_number is not null
            and      wt.open_time between 0 and 1439
            and      wt.close_time between 0 and 1439
            order by random()
            limit    1;
            """
        )
        assert venue_id is not None
        return venue_id

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            # Valid ID
            (False, not_raises(TypeError)),
            # Invalid ID
            (True, pytest.raises(TypeError)),
        ],
    )
    async def test_specific_venue(
        self,
        is_fake,
        expected_error,
        ttftt_engine,
        ttftt_engine_context,
        db_protocol_rollback,
    ):
        self.GQL_FILE_PATH = 'tests/venue/queries/specific_venue.gql'

        with expected_error:
            conn = db_protocol_rollback.connection

            venue_id = 999999 if is_fake else await self._get_venue_id(conn)

            result = await ttftt_engine.execute(
                self._read_gql(),
                context=ttftt_engine_context,
                variables={
                    'venue_id': venue_id,
                    'month': datetime.datetime.now().month,
                    'year': datetime.datetime.now().year,
                },
            )
            assert result['data']['specific_venue']
            assert result['data']['specific_venue']['venue_id'] == venue_id
            assert result['data']['specific_venue']['venue_name']
            assert result['data']['specific_venue']['venue_type']
            assert result['data']['specific_venue']['venue_geo']['address']
            assert result['data']['specific_venue']['venue_geo']['city'][
                'seo_entity_name'
            ]
            assert result['data']['specific_venue']['venue_geo']['region'][
                'seo_entity_name'
            ]
            assert (
                result['data']['specific_venue']['venue_images'][0][
                    'entity_id'
                ]
                == venue_id
            )
            assert result['data']['specific_venue']['collection'][
                'collection_name'
            ]
            assert (
                result['data']['specific_venue']['collection'][
                    'has_public_page'
                ]
                is not None
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'can_return_favorite_spaces',
            'can_return_all_spaces',
        ],
    )
    async def test_venue_spaces(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        account_protocol,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection
        account = account_protocol.account
        ttftt_engine_context['req']['account'] = account

        # get ID of venue with only inactive spaces
        venue = await conn.fetchrow(
            """
            select  v.venue_id
            from    venue v
            join    "space"s on v.venue_id = s.venue_id
            where   s.is_active is true
            order   by random()
            limit   1;
            """
        )
        assert venue
        venue_id = venue.get('venue_id')
        assert venue_id

        # get the total venue spaces number
        spaces_number = await conn.fetchval(
            """
            select  count(1)
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            where   v.venue_id = $1;
            """,
            venue_id,
        )

        # get any active space of the venue
        active_space_id = await conn.fetchval(
            """
            select  s.space_id
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            where   v.venue_id = $1
            and     s.is_active is true
            limit   1;
            """,
            venue_id,
        )
        assert active_space_id

        if test_case == 'can_return_favorite_spaces':
            # set the space as favorite
            async with db_connected_protocol.connection.acquire() as _conn:
                await _conn.execute(
                    """
                    insert into rel_account_favorite_space(account_id, space_id)
                    values ($1, $2);
                    """,
                    account.account_id,
                    active_space_id,
                )

        variables = {
            'venue_id': venue_id,
            'show_all_spaces': True,
        }

        result = await ttftt_engine.execute(
            self._read_gql(), context=ttftt_engine_context, variables=variables
        )

        assert (
            len(result['data']['specific_venue']['venue_spaces'])
            == spaces_number
        )
        spaces = result['data']['specific_venue']['venue_spaces']
        assert any(space['is_favorite'] for space in spaces) == (
            test_case == 'can_return_favorite_spaces'
        )

        async with db_connected_protocol.connection.acquire() as _conn:
            await _conn.execute(
                """
                delete from rel_account_favorite_space
                where account_id = $1
                and space_id = $2;
                """,
                account.account_id,
                active_space_id,
            )
