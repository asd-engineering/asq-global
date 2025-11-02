"""
backend.tests.collection_social_media.test_resolvers
"""

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestAllCollectionSocialMediaResolver(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/collection_social_media/queries/get_collection.gql'

    async def test_all_collection_social_media_resolver(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                update collection set has_public_page = true;
                """
            )

            collection_slug = await conn.fetchval(
                """
                select  c.slug
                from    collection c
                join    rel_collection_social_media rcsm on c.collection_id = rcsm.collection_id
                join    social_media sm on rcsm.social_media_id = sm.social_media_id
                join    social_media_label sml on sm.social_media_id = sml.social_media_id
                order by random()
                limit   1;
                """
            )
        assert collection_slug

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={'slug': collection_slug},
        )
        assert result['data']['get_collection']['social_media']

        async with db_connected_protocol.connection.acquire() as conn:
            await conn.execute(
                """
                update collection set has_public_page = false;
                """
            )
