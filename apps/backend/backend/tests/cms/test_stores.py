"""
backend.tests.cms.test_stores
"""
import json

import pytest

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.cms.extractors.protocols import (
    ExtractedCMSWebhookDataProtocol,
)
from backend.apps.cms.stores.cached_cms_story import CachedCMSStory
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.apps.cms.stores.published_cms_story import PublishedCMSStory
from backend.apps.cms.stores.specific_cms_story import SpecificCachedCMSStory
from backend.main import settings
from backend.tests.cms import MOCKED_WEBHOOK_DATA
from backend.tests.conftest import MockResponse
from backend.utils.requests_mocks import STORYBLOK_HOW_TO_ARTICLES_RESPONSE


@pytest.mark.asyncio
class TestCachedCMSStory:
    @staticmethod
    def _get_cms_story_protocol(test_case):
        story_nl, story_en = None, None

        if test_case in (
            'can_cache_the_story',
            'no_cache_object',
            'no_story_en',
        ):
            story_nl = {'nl': 'Dit is een verhaal'}

            if test_case != 'no_story_en':
                story_en = {'en': 'This is a story'}
        else:
            story_en = {'en': 'This is a story'}

        return CMSStoryProtocol(
            story_nl=story_nl,
            story_en=story_en,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'can_cache_the_story',
            'no_cache_object',
            'no_story_nl',
            'no_story_en',
        ],
    )
    async def test_cached_cms_story(self, test_case, mocked_aiohttp_request):
        store = CachedCMSStory(request=mocked_aiohttp_request)

        if test_case == 'no_cache_object':
            mocked_aiohttp_request.app['redis'] = None

        extracted_cms_webhook_data_protocol = ExtractedCMSWebhookDataProtocol(
            cms_webhook_data=MOCKED_WEBHOOK_DATA,
        )
        store.input(extracted_cms_webhook_data_protocol)
        assert not store.is_active()

        cms_story_protocol = self._get_cms_story_protocol(test_case)
        store.input(cms_story_protocol)
        assert store.is_active()

        result = await store.output()
        assert isinstance(result, CMSStoryProtocol)
        assert bool(result.story_nl) == (test_case == 'can_cache_the_story')

        if test_case == 'can_cache_the_story':
            mixin = CacheMixin()
            cache_key = f'cms_story:{MOCKED_WEBHOOK_DATA["full_slug"]}'
            cache_result = await mixin.get_cached_result(
                cache=mocked_aiohttp_request.app['redis'],
                key=cache_key,
            )
            assert cache_result == {
                'nl': {'nl': 'Dit is een verhaal'},
                'en': {'en': 'This is a story'},
            }


@pytest.mark.asyncio
class TestPublishedCMSStory:
    @staticmethod
    def _get_extracted_cms_webhook_protocol(test_case):
        webhook_data = MOCKED_WEBHOOK_DATA.copy()

        if test_case == 'no_story_id':
            webhook_data.pop('story_id')
        elif test_case == 'no_story_full_slug':
            webhook_data.pop('full_slug')
        elif test_case == 'story_slug_is_not_in_the_whitelist':
            webhook_data['full_slug'] = 'wrong_slug'

        return ExtractedCMSWebhookDataProtocol(
            cms_webhook_data=webhook_data,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'happy_path',
            'no_storyblok_token',
            'no_story_id',
            'no_story_full_slug',
            'story_slug_is_not_in_the_whitelist',
        ],
    )
    async def test_published_cms_story(
        self,
        mocker,
        test_case,
    ):
        store = PublishedCMSStory()

        extracted_cms_webhook_protocol = (
            self._get_extracted_cms_webhook_protocol(test_case)
        )
        store.input(extracted_cms_webhook_protocol)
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
                {'story': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]}
            ),
            200,
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        result = await store.output()
        assert isinstance(result, CMSStoryProtocol)

        assert bool(result.story_nl) == (test_case == 'happy_path')
        assert bool(result.story_en) == (test_case == 'happy_path')

        # reverting temporary monkeypatching
        settings.STORYBLOK_AUTH_TOKEN = initial_token


@pytest.mark.asyncio
class TestSpecificCachedCMSStory:
    @staticmethod
    def _get_cms_story_protocol(test_case):
        story_nl, story_en = None, None

        if test_case in (
            'can_cache_the_story',
            'no_cache_object',
            'no_story_en',
        ):
            story_nl = {'nl': 'Dit is een verhaal'}

            if test_case != 'no_story_en':
                story_en = {'en': 'This is a story'}
        else:
            story_en = {'en': 'This is a story'}

        return CMSStoryProtocol(
            story_nl=story_nl,
            story_en=story_en,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'can_get_cached_home_story',
            'no_cache_key_match',
        ],
    )
    async def test_specific_cached_cms_story(
        self, test_case, mocked_aiohttp_request
    ):
        slug = 'home'
        if test_case == 'no_cache_key_match':
            slug = 'wrong_slug'

        store = SpecificCachedCMSStory(
            request=mocked_aiohttp_request, slug=slug
        )

        if test_case == 'can_get_cached_home_story':
            mixin = CacheMixin()
            cache_key = f'cms_story:{slug}'
            await mixin.cache_result(
                cache=mocked_aiohttp_request.app['redis'],
                key=cache_key,
                target={
                    'nl': {'story': 1},
                    'en': {'story': 2},
                },
                ttl=100000,
            )

        result = await store.output()
        assert isinstance(result, CMSStoryProtocol)
        assert bool(result.story_nl) == (
            test_case == 'can_get_cached_home_story'
        )

        if test_case == 'can_get_cached_home_story':
            assert result.story_nl == {'story': 1}
            assert result.story_en == {'story': 2}
