"""
backend.tests.blog.test_stores
"""

import json

import pytest

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.base.validators.models import PaginationModel
from backend.apps.blog.extractors.protocols import (
    ExtractedBlogArticleSlugProtocol,
    ExtractedCMSPreviewProtocol,
)
from backend.apps.blog.stores.all_blog_articles import AllBlogArticles
from backend.apps.blog.stores.specific_blog_article import SpecificBlogArticle
from backend.apps.cms.stores.protocols import (
    CMSStoryProtocol,
    CMSStoriesProtocol,
)
from backend.main import settings
from backend.tests.conftest import MockResponse, not_raises
from backend.utils.exceptions import NotFoundError
from backend.utils.requests_mocks import (
    STORYBLOK_HOW_TO_ARTICLES_RESPONSE,
)


@pytest.mark.asyncio
class TestAllBlogArticles:
    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'no_storyblok_token',
        ],
    )
    async def test_all_how_to_articles(self, mocker, test_case):
        store = AllBlogArticles(prefix='blog')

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
            locale=LocaleType.NL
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

        result = await store.output()
        assert isinstance(result, CMSStoriesProtocol)

        if test_case != 'happy_path':
            assert not result.stories_nl
        else:
            assert result.stories_nl
            assert result.total_pages == 1
            assert result.per_page == 5
            assert (
                result.stories_nl[0]['name']
                == STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]['name']
            )

        # reverting temporary monkeypatching
        settings.STORYBLOK_AUTH_TOKEN = initial_token


@pytest.mark.asyncio
class TestSpecificBlogArticle:
    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('no_storyblok_token', pytest.raises(NotFoundError)),
            ('wrong_slug', not_raises(Exception)),
        ],
    )
    async def test_specific_blog_article(
        self, mocker, test_case, expected_error
    ):
        store = SpecificBlogArticle(prefix='how-to')

        extracted_blog_article_slug_protocol = (
            ExtractedBlogArticleSlugProtocol(slug='how-to-create-a-booking')
        )
        store.input(extracted_blog_article_slug_protocol)
        assert not store.is_active()

        extracted_cms_preview_protocol = ExtractedCMSPreviewProtocol(
            preview=True
        )
        store.input(extracted_cms_preview_protocol)
        assert not store.is_active()

        extracted_locale_protocol = ExtractedLocaleProtocol(
            locale=LocaleType.NL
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
            json.dumps(
                {
                    'story': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]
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
            story = result.story_nl['story']

            if test_case == 'happy_path':
                assert result.story_nl
                assert not result.story_en
                assert (
                    story['name']
                    == STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]['name']
                )
            else:
                assert not story

        # reverting temporary monkeypatching
        settings.STORYBLOK_AUTH_TOKEN = initial_token
