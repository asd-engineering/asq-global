"""
backend.apps.helpdesk.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.helpdesk.stores.protocols import (
    FAQCategoriesProtocol,
    FAQCategoryStoriesProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    FAQCategoriesProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _faq_categories: FAQCategoriesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            category.model_dump()
            for category in self._faq_categories.faq_categories
        ]
        return GraphOutroProtocol(response=response, is_ready=True)


class ListedStories(Flowable):
    """
    FAQCategoryStoriesProtocol -> ( ListedStories ) -> GraphOutroProtocol
    """

    # Inputs
    _faq_category_stories: FAQCategoryStoriesProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = {
            'stories': [
                story.model_dump()
                for story in self._faq_category_stories.faq_stories
            ],
            'total': self._faq_category_stories.total_pages,
            'per_page': self._faq_category_stories.per_page,
        }
        return GraphOutroProtocol(response=response, is_ready=True)
