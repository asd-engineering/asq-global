"""
backend.tests.slug.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestSpecificInstanceBySlugResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/slug/queries/specific_instance_by_slug.gql'

    @pytest.mark.parametrize(
        'test_case',
        [
            'venue_is_active',
            'venue_is_not_active',
        ],
    )
    async def test_venue_instance_by_slug(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # Get slug of the venue
        venue_url = await conn.fetchval(
            """
            select  v.venue_url
            from    venue v
            join    organisation o on v.organisation_id = o.organisation_id
            join    rel_organisation_collection roc on o.organisation_id = roc.organisation_id
            join    collection c on roc.collection_id = c.collection_id
            join    geo g on v.venue_id = g.geo_id
            join    working_time wt on v.venue_id = wt.venue_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            where   v.is_deleted is false
            order by random()
            limit   1;
            """
        )
        assert venue_url

        if test_case == 'venue_is_not_active':
            async with db_connected_protocol.connection.acquire() as conn:
                await conn.execute(
                    """
                    update  venue
                    set     is_active = false
                    where   venue_url = $1;
                    """,
                    venue_url,
                )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'slug': venue_url,
            },
        )
        assert result['data']['specific_instance_by_slug']['venue_id']
        assert (
            result['data']['specific_instance_by_slug']['venue_tags']
            is not None
        )
        assert result['data']['specific_instance_by_slug']['collection'][
            'collection_name'
        ]

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                update  venue
                set     is_active = true
                where   venue_url = $1 and is_active = false;
                """,
                venue_url,
            )

    @pytest.mark.parametrize(
        'test_case',
        [
            'space_is_active',
            'space_is_not_active',
        ],
    )
    async def test_space_instance_by_slug(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        test_case,
    ):
        conn = db_protocol_rollback.connection

        # Get slug of the space
        space_url = await conn.fetchval(
            """
            select  s.space_url
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    geo g on v.geo_id = g.geo_id
            where   s.is_deleted = false and s.is_active = true
            order   by random()
            limit   1;
            """
        )

        if test_case == 'space_is_not_active':
            async with db_connected_protocol.connection.acquire() as conn:
                await conn.execute(
                    """
                    update  "space"
                    set     is_active = false
                    where   space_url = $1;
                    """,
                    space_url,
                )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'slug': space_url},
        )
        space = result['data']['specific_instance_by_slug']
        assert space['space_id']
        assert space['seo']['h1']
        assert space['seo']['h2']
        assert space['seo']['meta_title']
        assert space['seo']['meta_description']
        assert space['seo_extra'][0]['title']
        assert space['seo_extra'][0]['description']
        assert space['faqs'][0]['question']
        assert space['faqs'][0]['answer']

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                update  "space"
                set     is_active = true
                where   space_url = $1 and is_active = false;
                """,
                space_url,
            )
