"""
backend.tests.test_helper_functions
"""
import json

import pytest

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.tests.conftest import MockResponse
from backend.utils.i18n.translator import t
from backend.utils.misc import warm_up_cache
from backend.utils.requests_mocks import STORYBLOK_HOW_TO_ARTICLES_RESPONSE


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'locale,file_name,key,expected_result',
    [
        # Valid English translation
        ('EN', 'common', 'common.yes', 'Yes'),
        # Valid Dutch translation
        ('NL', 'common', 'common.yes', 'Ja'),
        # Missing locale
        (None, 'common', 'common.yes', None),
        # Missing filename
        ('EN', None, 'common.yes', None),
        # Missing key
        ('EN', 'common', None, None),
        # Invalid locale
        ('GE', 'common', 'common.yes', None),
        # Invalid filename
        ('EN', 'invalid', 'common.yes', None),
        # Invalid key
        ('EN', 'common', 'common.invalid_key', None),
    ],
)
async def test_get_translation(locale, file_name, key, expected_result):
    translation = t(locale, file_name, key)
    assert translation == expected_result


async def test_cache_warm_up(web_app, mocker):
    _cache = web_app['redis']
    mixin = CacheMixin()

    # check there is no key in cache
    home_page = await mixin.get_cached_result(_cache, 'cms_story:home')
    assert not home_page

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

    await warm_up_cache(app=web_app)

    # check there is a key in cache
    home_page = await mixin.get_cached_result(_cache, 'cms_story:home')
    assert home_page
