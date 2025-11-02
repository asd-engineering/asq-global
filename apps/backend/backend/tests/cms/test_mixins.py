"""
backend.tests.cms.test_mixins
"""

import json

import pytest

from backend.apps.account.types import LocaleType
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.tests.conftest import MockResponse, not_raises
from backend.utils.exceptions import JsonBadRequest
from backend.utils.requests_mocks import (
    STORYBLOK_HOW_TO_ARTICLES_RESPONSE,
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
    STORYBLOK_LINKS_API_RESPONSE,
)


@pytest.mark.asyncio
class TestCMSStoryMixin:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('can_fetch_story', not_raises(Exception)),
            ('no_story_id_or_slug', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_fetch_story(
        self,
        test_case,
        expected_error,
        mocker,  # conftest fixture
    ):
        mixin = CMSStoryMixin()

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

        story_id = '1234567' if test_case == 'can_fetch_story' else None
        with expected_error:
            story = await mixin.fetch_story(story_id=story_id)
            assert story

    async def test_fetch_stories(
        self,
        mocker,  # conftest fixture
    ):
        mixin = CMSStoryMixin()
        per_page = 10
        total_pages = 10

        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(
                {'stories': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories']}
            ),
            200,
            headers={
                'Per-Page': per_page,
                'Total': total_pages,
            },
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        stories, _per_page, _total_pages = await mixin.fetch_stories()
        assert stories
        assert _per_page == per_page
        assert _total_pages == total_pages

    async def test_extract_category_names(self):
        mixin = CMSStoryMixin()
        category = STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0]
        name_nl, name_en = mixin._extract_category_names(category)
        assert name_nl == name_en == category['name']

    @pytest.mark.parametrize(
        'test_case',
        [
            'story_for_single_view',
            'story_for_listing_view',
        ],
    )
    async def test_extract_story_truncated_content(self, test_case):
        mixin = CMSStoryMixin()
        story = STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]
        content = mixin._extract_story_truncated_content(
            story, multiple=test_case == 'story_for_listing_view'
        )
        assert content

    async def test_extract_category_slugs(self):
        mixin = CMSStoryMixin()
        category = STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0]
        slug_nl, slug_en = mixin._extract_category_slugs(category)
        assert slug_nl == slug_en == category['slug']

    @pytest.mark.parametrize(
        'use_full_slug',
        [True, False],
    )
    async def test_extract_story_slugs(self, use_full_slug):
        mixin = CMSStoryMixin()
        story = STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]
        slug_nl, slug_en = mixin._extract_story_slugs(
            story, use_full_slug=use_full_slug
        )

        if use_full_slug:
            assert slug_nl == story['default_full_slug']
            assert slug_en == story['translated_slugs'][0]['path']
        else:
            assert slug_nl == story['slug']
            assert (
                slug_en == story['translated_slugs'][0]['path'].split('/')[-1]
            )

    @pytest.mark.parametrize(
        'locale',
        [LocaleType.NL, LocaleType.EN],
    )
    async def test_extract_story_name(self, locale):
        mixin = CMSStoryMixin()
        story = STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]
        name = mixin._extract_story_name(story, locale)

        if locale == LocaleType.NL:
            assert name == story['name']
        else:
            assert name == story['translated_slugs'][0]['name']

    @pytest.mark.parametrize(
        'test_case',
        [
            'extract_single_story_nl',
            'extract_single_story_en',
            'extract_multiple_stories_nl',
            'extract_multiple_stories_en',
            'use_full_slug',
        ],
    )
    async def test_extract_stories(self, test_case):
        mixin = CMSStoryMixin()
        if test_case in (
            'extract_multiple_stories_nl',
            'extract_multiple_stories_en',
        ):
            response = STORYBLOK_HOW_TO_ARTICLES_RESPONSE
        else:
            response = {
                'story': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]
            }

        use_full_slug = test_case == 'use_full_slug'
        extract_multiple = test_case in (
            'extract_multiple_stories_nl',
            'extract_multiple_stories_en',
        )
        locale = LocaleType.NL
        if test_case in (
            'extract_single_story_en',
            'extract_multiple_stories_en',
        ):
            locale = LocaleType.EN

        stories = mixin.extract_stories(
            response,
            locale=locale,
            multiple=extract_multiple,
            use_full_slug=use_full_slug,
        )

        if test_case in (
            'extract_multiple_stories_nl',
            'extract_multiple_stories_en',
        ):
            assert isinstance(stories, list)
            assert stories
        else:
            assert isinstance(stories, dict)
            assert stories

    async def test_extract_categories(self):
        mixin = CMSStoryMixin()
        response = STORYBLOK_LINKS_API_RESPONSE

        categories = mixin.extract_categories(response)
        assert isinstance(categories, list)
        assert categories

    async def test_get_links(
        self,
        mocker,  # conftest fixture
    ):
        mixin = CMSStoryMixin()

        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_LINKS_API_RESPONSE),
            200,
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        links = await mixin.get_links()
        assert links == STORYBLOK_LINKS_API_RESPONSE
