"""
backend.tests.helpdesk.test_resolvers
"""

import json

import pytest

from backend.apps.database.resources.query_mixin import GQLReadingMixin
from backend.tests.conftest import MockResponse
from backend.tests.helpdesk import MOCKED_FAQ_CATEGORIES
from backend.utils.requests_mocks import (
    STORYBLOK_LINKS_API_RESPONSE,
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
)


@pytest.mark.asyncio
class TestAllFAQCategoriesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/helpdesk/queries/get_all_faq_categories.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_LINKS_API_RESPONSE), 200
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_all_faq_categories')
        assert (
            result['data']['get_all_faq_categories'][0]
            == MOCKED_FAQ_CATEGORIES[0]
        )


@pytest.mark.asyncio
class TestAllFAQCategoryStoriesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/helpdesk/queries/get_all_faq_category_stories.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE),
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
                'category_slug': 'some-slug',
                'pagination': {
                    'page': 1,
                    'size': 10,
                },
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_all_faq_category_stories')
        stories = result['data']['get_all_faq_category_stories']['stories']
        assert stories
        assert len(stories) == 1
        assert (
            stories[0]['name']
            == STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0]['name']
        )
        assert result['data']['get_all_faq_category_stories']['per_page'] == 5
        assert result['data']['get_all_faq_category_stories']['total'] == 1


@pytest.mark.asyncio
class TestGetHelpdeskStoryQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/helpdesk/queries/get_helpdesk_story.gql'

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
                {
                    'story': STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE[
                        'stories'
                    ][0]
                }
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
                'story_slug': 'some-slug',
                'preview': True,
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('get_helpdesk_story')
        story = json.loads(result['data']['get_helpdesk_story']['story'])
        assert story['story']
        assert (
            story['story']['name']
            == STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0]['name']
        )


@pytest.mark.asyncio
class TestSearchHelpdeskStoriesQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/helpdesk/queries/search_helpdesk_stories.gql'

    @pytest.mark.asyncio
    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        mocker,  # pytest fixture
    ):
        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE),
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
                'search_term': 'some thing',
            },
        )
        assert result.get('errors') is None

        # Checks the result of query has been successfully retrieved
        assert result.get('data').get('search_helpdesk_stories')
        stories = result['data']['search_helpdesk_stories']['stories']
        assert stories
        assert len(stories) == 1
        assert (
            json.loads(stories[0]['story'])['name']
            == STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0]['name']
        )
