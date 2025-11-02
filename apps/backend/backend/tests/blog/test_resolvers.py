"""
backend.tests.blog.test_resolvers
"""

import json

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import MockResponse
from backend.utils.requests_mocks import (
    STORYBLOK_HOW_TO_ARTICLES_RESPONSE,
)


@pytest.mark.asyncio
class TestAllHowToArticlesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/blog/queries/get_all_how_to_articles.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_HOW_TO_ARTICLES_RESPONSE),
            200,
            headers={
                'Per-Page': 5,
                'Total': 1,
            },
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'pagination': {
                    'page': 1,
                    'size': 10,
                },
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_all_how_to_articles')
        stories = result['data']['get_all_how_to_articles']['stories']
        assert stories
        assert len(stories) == 1
        assert (
            json.loads(stories[0]['story'])['name']
            == STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]['name']
        )
        assert result['data']['get_all_how_to_articles']['per_page'] == 5
        assert result['data']['get_all_how_to_articles']['total'] == 1


@pytest.mark.asyncio
class TestGetHowToArticleQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/blog/queries/get_how_to_article.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(
                {'story': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]}
            ),
            200,
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'article_slug': 'some-slug',
                'preview': False,
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_how_to_article')
        story = json.loads(result['data']['get_how_to_article']['story'])
        assert story['story']
        assert (
            story['story']['name']
            == STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]['name']
        )


@pytest.mark.asyncio
class TestAllBlogArticlesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/blog/queries/get_all_blog_articles.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_HOW_TO_ARTICLES_RESPONSE),
            200,
            headers={
                'Per-Page': 5,
                'Total': 1,
            },
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'pagination': {
                    'page': 1,
                    'size': 10,
                },
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_all_blog_articles')
        stories = result['data']['get_all_blog_articles']['stories']
        assert stories
        assert len(stories) == 1
        assert (
            json.loads(stories[0]['story'])['name']
            == STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]['name']
        )
        assert result['data']['get_all_blog_articles']['per_page'] == 5
        assert result['data']['get_all_blog_articles']['total'] == 1


@pytest.mark.asyncio
class TestGetBlogArticleQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/blog/queries/get_blog_article.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(
                {'story': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]}
            ),
            200,
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables={
                'article_slug': 'some-slug',
                'preview': False,
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_blog_article')
        story = json.loads(result['data']['get_blog_article']['story'])
        assert story['story']
        assert (
            story['story']['name']
            == STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]['name']
        )
