"""
backend.tests.helpdesk.test_signals
"""

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.helpdesk.models import (
    FAQCategoryModel,
    FAQCategoryStoryModel,
)
from backend.apps.helpdesk.signals.listed import Listed, ListedStories
from backend.apps.helpdesk.stores.protocols import (
    FAQCategoriesProtocol,
    FAQCategoryStoriesProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    @staticmethod
    def _get_all_faq_categories_protocol():
        record = {
            'faq_category_name_nl': 'Naam',
            'faq_category_name_en': 'Name',
            'faq_category_slug_en': 'slug',
            'faq_category_slug_nl': 'slug',
        }
        return FAQCategoriesProtocol(
            faq_categories=[FAQCategoryModel(**record)]
        )

    @staticmethod
    def _get_all_faq_category_stories_protocol():
        record = {
            'name': 'Name',
            'truncated_content': 'Some content',
            'slug_nl': 'slug',
            'slug_en': 'slug',
            'raw_content': 'af,sjhglg',
        }
        return FAQCategoryStoriesProtocol(
            faq_stories=[FAQCategoryStoryModel(**record)],
            total_pages=1,
            per_page=1,
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Listed, '_get_all_faq_categories_protocol', GraphOutroProtocol),
            (
                ListedStories,
                '_get_all_faq_category_stories_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
