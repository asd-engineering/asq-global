"""
backend.tests.cms.test_signals
"""

import pytest

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import ExtractedLocaleProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.cms.signals.listed import Listed
from backend.apps.cms.signals.read import Read, Read_
from backend.apps.cms.stores.protocols import (
    CMSStoryProtocol,
    CMSStoriesProtocol,
)
from backend.utils.requests_mocks import STORYBLOK_HOW_TO_ARTICLES_RESPONSE


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_cms_story_protocol():
        return CMSStoryProtocol(
            story_nl=STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0],
            story_en=STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0],
        )

    @staticmethod
    def _get_cms_stories_protocol():
        return CMSStoriesProtocol(
            stories_nl=STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'],
            stories_en=STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'],
            per_page=1,
            total_pages=1,
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Read_, '_get_cms_story_protocol', OutroProtocol),
            (Read, '_get_cms_story_protocol', GraphOutroProtocol),
            (Listed, '_get_cms_stories_protocol', GraphOutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        if signal_class in (Read, Listed):
            signal_.input(ExtractedLocaleProtocol(locale=LocaleType.EN))
            assert not signal_.is_active()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert result.response is not None
        assert result.is_ready
