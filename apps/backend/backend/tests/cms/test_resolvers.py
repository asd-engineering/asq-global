"""
backend.tests.cms.test_resolvers
"""

import pytest

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetHomePageCMSContent(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/cms/queries/get_home_page_cms_content.gql'

    @pytest.mark.asyncio
    async def test_get_home_page_cms_content_query(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        mixin = CacheMixin()
        cache_key = 'cms_story:home'
        await mixin.cache_result(
            cache=ttftt_engine_context.req.app['redis'],
            key=cache_key,
            target={
                'nl': {'story': 1},
                'en': {'story': 2},
            },
            ttl=100000,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_home_page_cms_content')
        story = result['data']['get_home_page_cms_content']['story']
        assert story == '{"story": 1}'


@pytest.mark.asyncio
class TestGetFooterCMSContent(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/cms/queries/get_footer_cms_content.gql'

    @pytest.mark.asyncio
    async def test_get_footer_cms_content(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        mixin = CacheMixin()
        cache_key = 'cms_story:blocks/footer'
        await mixin.cache_result(
            cache=ttftt_engine_context.req.app['redis'],
            key=cache_key,
            target={
                'nl': {'story': 2},
                'en': {'story': 3},
            },
            ttl=100000,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_footer_cms_content')
        story = result['data']['get_footer_cms_content']['story']
        assert story == '{"story": 2}'


@pytest.mark.asyncio
class TestGetAboutUsCMSContent(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/cms/queries/get_about_us_cms_content.gql'

    @pytest.mark.asyncio
    async def test_get_about_us_cms_content(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        mixin = CacheMixin()
        cache_key = 'cms_story:about-us'
        await mixin.cache_result(
            cache=ttftt_engine_context.req.app['redis'],
            key=cache_key,
            target={
                'nl': {'story': 3},
                'en': {'story': 4},
            },
            ttl=100000,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_about_us_cms_content')
        story = result['data']['get_about_us_cms_content']['story']
        assert story == '{"story": 3}'


@pytest.mark.asyncio
class TestGetHomeVendorCMSContent(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/cms/queries/get_home_vendor_cms_content.gql'

    @pytest.mark.asyncio
    async def test_get_home_vendor_cms_content(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
    ):
        mixin = CacheMixin()
        cache_key = 'cms_story:vendor'
        await mixin.cache_result(
            cache=ttftt_engine_context.req.app['redis'],
            key=cache_key,
            target={
                'nl': {'story': 4},
                'en': {'story': 5},
            },
            ttl=100000,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_home_vendor_cms_content')
        story = result['data']['get_home_vendor_cms_content']['story']
        assert story == '{"story": 4}'
