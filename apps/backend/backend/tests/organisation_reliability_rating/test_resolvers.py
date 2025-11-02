"""
backend.tests.organisation_reliability_rating.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestSpaceOrganisationRatingResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/organisation_reliability_rating/queries/specific_instance_by_slug.gql'

    async def test_space_organisation_rating(
        self,
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # get random space slug
        slug = await conn.fetchval(
            """
            select  s.space_url
            from    "space" s
            join    venue v on s.venue_id = v.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    geo g on v.geo_id = g.geo_id
            where   s.is_deleted is false and s.is_active = true
            order by random()
            limit   1;
            """
        )
        assert slug

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'slug': slug,
            },
        )
        assert result['data']['specific_instance_by_slug']
        assert result['data']['specific_instance_by_slug']['space_id']
        assert (
            result['data']['specific_instance_by_slug']['organisation_rating'][
                'score'
            ]
            is not None
        )


@pytest.mark.asyncio
class TestVenueOrganisationRatingResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/organisation_reliability_rating/queries/specific_instance_by_slug.gql'

    async def test_venue_organisation_rating(
        self,
        db_protocol_rollback,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        conn = db_protocol_rollback.connection

        # get random venue slug
        slug = await conn.fetchval(
            """
            select  v.venue_url
            from    venue v
            join    geo g on v.geo_id = g.geo_id
            join    working_time wt on v.venue_id = wt.venue_id
            join    organisation o on v.organisation_id = o.organisation_id
            join    account_organisation_role aor on o.organisation_id = aor.organisation_id
            and     aor.role_id in (
                        select  role_id
                        from    "role"
                        where   role_type = 'OWNER'::roletype
                        or      role_type = 'VENUE_MANAGER'::roletype
                    )
            where   v.is_deleted is false
            order by random()
            limit   1;
            """
        )
        assert slug

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'slug': slug,
            },
        )
        assert result['data']['specific_instance_by_slug']
        assert result['data']['specific_instance_by_slug']['venue_id']
        assert (
            result['data']['specific_instance_by_slug']['organisation_rating'][
                'score'
            ]
            is not None
        )
