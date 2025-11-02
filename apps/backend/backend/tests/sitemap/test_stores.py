"""
backend.tests.sitemap.test_stores
"""

import json

import pytest

from backend.apps.sitemap.stores.all_locations import (
    AllLocationLinks,
    AllSeoEntityLinks,
)
from backend.apps.sitemap.stores.protocols import (
    LocationLinksProtocol,
    SeoEntityLinksProtocol,
    StoriesProtocol,
    StaticPagesProtocol,
)
from backend.apps.sitemap.stores.static_pages import AllStaticPages
from backend.apps.sitemap.stores.storyblok_stories import StoryblokStories
from backend.main import settings
from backend.tests.conftest import MockResponse
from backend.utils.requests_mocks import (
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
)


@pytest.mark.asyncio
class TestAllLocationLinks:
    async def test_all_location_links(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        store = AllLocationLinks()

        # get any collection URL
        collection_slug = await conn.fetchval(
            """
            select slug from collection where has_public_page is false order by random() limit 1;
            """
        )
        assert collection_slug

        await conn.execute(
            """
            update collection set has_public_page = true where slug = $1;
            """,
            collection_slug,
        )

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, LocationLinksProtocol)

        assert result.records
        links = [record.link for record in result.records]

        collection_url = f'{settings.SITE_URL}/organisation{collection_slug}'
        assert collection_url in links

        # get any active space URL
        space_url = await conn.fetchval(
            """
            select  s.space_url
            from    "space" s
            where   s.is_active is true
            order   by random()
            limit   1;
            """
        )
        assert space_url

        expected_space_url = f'{settings.SITE_URL}/customer/space{space_url}'
        assert expected_space_url in links

        # get any active venue URL
        venue_url = await conn.fetchval(
            """
            select  v.venue_url
            from    venue v
            where   v.is_active is true
            order   by random()
            limit   1;
            """
        )
        assert venue_url

        expected_venue_url = f'{settings.SITE_URL}/customer/venue{venue_url}'
        assert expected_venue_url in links


@pytest.mark.asyncio
class TestAllSeoEntityLinks:
    async def test_all_location_links(self, db_protocol_rollback):
        store = AllSeoEntityLinks()

        settings.STORYBLOK_AUTH_TOKEN = 'some_token'

        store.input(db_protocol_rollback)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, SeoEntityLinksProtocol)
        assert result.records


@pytest.mark.skip(
    reason='Implement blog stories fetching from links API first'
)
@pytest.mark.asyncio
class TestStoryblokStories:
    @pytest.mark.parametrize(
        'has_storyblok_token',
        [
            True,
            False,
        ],
    )
    async def test_storyblok_stories(self, has_storyblok_token, mocker):
        store = StoryblokStories()

        settings.STORYBLOK_AUTH_TOKEN = (
            'some_token' if has_storyblok_token else ''
        )
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE),
            200,
            headers={
                'Per-Page': 100,
                'Total': 1,
            },
        )

        assert store.is_active()

        if has_storyblok_token:
            mocker.patch(
                'aiohttp.ClientSession.get',
                return_value=mocked_api_call_response,
            )

        result = await store.output()
        assert isinstance(result, StoriesProtocol)
        assert bool(result.records) == has_storyblok_token

        if has_storyblok_token:
            assert (
                len(result.records) == 2
            )  # NL and EN objects of the same story

        settings.STORYBLOK_AUTH_TOKEN = ''


@pytest.mark.asyncio
class TestAllStaticPages:
    async def test_all_static_pages(self):
        store = AllStaticPages()

        result = await store.output()
        assert isinstance(result, StaticPagesProtocol)
        assert len(result.records) == 10
