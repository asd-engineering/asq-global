"""
backend.tests.helpdesk.test_stores
"""

import json

import pytest

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.base.validators.models import PaginationModel
from backend.apps.blog.extractors.protocols import ExtractedCMSPreviewProtocol
from backend.apps.cms.stores.protocols import (
    CMSStoryProtocol,
    CMSStoriesProtocol,
)
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedFAQCategorySlugProtocol,
    ExtractedFAQStorySlugProtocol,
    ExtractedSearchTermProtocol,
)
from backend.apps.helpdesk.stores.all_faq_categories import AllFaqCategories
from backend.apps.helpdesk.stores.all_faq_category_stories import (
    AllFaqCategoryStories,
    FoundHelpdeskStories,
)
from backend.apps.helpdesk.stores.protocols import (
    FAQCategoriesProtocol,
    FAQCategoryStoriesProtocol,
)
from backend.apps.helpdesk.stores.specific_helpdesk_story import (
    SpecificHelpdeskStory,
)
from backend.main import settings
from backend.tests.conftest import MockResponse, not_raises
from backend.utils.exceptions import NotFoundError
from backend.utils.requests_mocks import (
    STORYBLOK_LINKS_API_RESPONSE,
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
)


@pytest.mark.asyncio
class TestAllFaqCategories:
    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'no_storyblok_token',
        ],
    )
    async def test_all_faq_categories(self, mocker, test_case):
        store = AllFaqCategories()
        assert store.is_active()

        # temporary monkeypatching Storyblok settings (just in case mock API call is not available)
        initial_token = settings.STORYBLOK_AUTH_TOKEN
        if test_case == 'no_storyblok_token':
            settings.STORYBLOK_AUTH_TOKEN = None
        else:
            settings.STORYBLOK_AUTH_TOKEN = (
                '11111'  # mocked token instead of real one
            )

        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(STORYBLOK_LINKS_API_RESPONSE), 200
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await store.output()
        assert isinstance(result, FAQCategoriesProtocol)

        if test_case != 'happy_path':
            assert not result.faq_categories
        else:
            assert result.faq_categories
            assert result.faq_categories[0].faq_category_slug_nl == list(
                STORYBLOK_LINKS_API_RESPONSE['links'].values()
            )[0]['slug'].replace('helpdesk/', '')

            # reverting temporary monkeypatching
            settings.STORYBLOK_AUTH_TOKEN = initial_token


@pytest.mark.asyncio
class TestAllFaqCategoryStories:
    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'no_storyblok_token',
        ],
    )
    async def test_all_faq_category_stories(self, mocker, test_case):
        store = AllFaqCategoryStories()

        extracted_faq_category_slug_protocol = (
            ExtractedFAQCategorySlugProtocol(slug='some-slug')
        )
        store.input(extracted_faq_category_slug_protocol)
        assert not store.is_active()

        extracted_pagination_protocol = ExtractedPaginationProtocol(
            pagination=PaginationModel(
                page=1,
                size=5,
                is_enabled=True,
            )
        )
        store.input(extracted_pagination_protocol)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.EN
        )
        store.input(extracted_locale_protocol)
        assert store.is_active()

        # temporary monkeypatching Storyblok settings (just in case mock API call is not available)
        initial_token = settings.STORYBLOK_AUTH_TOKEN
        if test_case == 'no_storyblok_token':
            settings.STORYBLOK_AUTH_TOKEN = None
        else:
            settings.STORYBLOK_AUTH_TOKEN = (
                '11111'  # mocked token instead of real one
            )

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

        result = await store.output()
        assert isinstance(result, FAQCategoryStoriesProtocol)

        if test_case != 'happy_path':
            assert not result.faq_stories
        else:
            assert result.faq_stories
            assert result.total_pages == 1
            assert result.per_page == 5
            assert (
                result.faq_stories[0].name
                == STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0][
                    'name'
                ]
            )

        # reverting temporary monkeypatching
        settings.STORYBLOK_AUTH_TOKEN = initial_token


@pytest.mark.asyncio
class TestSpecificHelpdeskStory:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('no_storyblok_token', pytest.raises(NotFoundError)),
            ('wrong_slug', not_raises(Exception)),
        ],
    )
    async def test_specific_helpdesk_story(
        self, mocker, test_case, expected_error
    ):
        store = SpecificHelpdeskStory()

        extracted_faq_story_slug_protocol = ExtractedFAQStorySlugProtocol(
            slug='tenants/how-to-create-a-booking'
        )
        store.input(extracted_faq_story_slug_protocol)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.EN
        )
        store.input(extracted_locale_protocol)
        assert not store.is_active()

        extracted_cms_preview_protocol = ExtractedCMSPreviewProtocol(
            preview=True
        )
        store.input(extracted_cms_preview_protocol)
        assert store.is_active()

        # temporary monkeypatching Storyblok settings (just in case mock API call is not available)
        initial_token = settings.STORYBLOK_AUTH_TOKEN
        if test_case == 'no_storyblok_token':
            settings.STORYBLOK_AUTH_TOKEN = None
        else:
            settings.STORYBLOK_AUTH_TOKEN = (
                '11111'  # mocked token instead of real one
            )

        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(
                {
                    'story': STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE[
                        'stories'
                    ][0]
                    if test_case != 'wrong_slug'
                    else None,
                }
            ),
            200,
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        with expected_error:
            result = await store.output()
            assert isinstance(result, CMSStoryProtocol)

            story = result.story_en['story']

            if test_case == 'happy_path':
                assert not result.story_nl
                assert result.story_en
                assert (
                    story['name']
                    == STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0][
                        'name'
                    ]
                )
            else:
                assert not story

        # reverting temporary monkeypatching
        settings.STORYBLOK_AUTH_TOKEN = initial_token


@pytest.mark.asyncio
class TestFoundHelpdeskStories:
    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'no_storyblok_token',
        ],
    )
    async def test_found_helpdesk_stories(self, mocker, test_case):
        store = FoundHelpdeskStories()

        extracted_search_term_protocol = ExtractedSearchTermProtocol(
            search_term='how to create a booking'
        )
        store.input(extracted_search_term_protocol)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.EN
        )
        store.input(extracted_locale_protocol)
        assert store.is_active()

        # temporary monkeypatching Storyblok settings (just in case mock API call is not available)
        initial_token = settings.STORYBLOK_AUTH_TOKEN
        if test_case == 'no_storyblok_token':
            settings.STORYBLOK_AUTH_TOKEN = None
        else:
            settings.STORYBLOK_AUTH_TOKEN = (
                '11111'  # mocked token instead of a real
            )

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

        result = await store.output()
        assert isinstance(result, CMSStoriesProtocol)

        if test_case != 'happy_path':
            assert not result.stories_en
            assert not result.stories_nl
        else:
            assert result.stories_en
            assert (
                result.stories_en[0]['name']
                == STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][0][
                    'name'
                ]
            )

        # reverting temporary monkeypatching
        settings.STORYBLOK_AUTH_TOKEN = initial_token
