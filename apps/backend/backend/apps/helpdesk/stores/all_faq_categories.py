"""
backend.apps.helpdesk.stores.all_faq_categories
"""

from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.helpdesk.models import FAQCategoryModel
from backend.apps.helpdesk.stores.protocols import FAQCategoriesProtocol
from backend.main import settings
from backend.reflow import Flowable


class AllFaqCategories(Flowable, CMSStoryMixin):
    """
    ( AllFaqCategories ) -> FAQCategoriesProtocol
    """

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> FAQCategoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        categories = []

        if not settings.STORYBLOK_AUTH_TOKEN:
            return FAQCategoriesProtocol(faq_categories=categories)

        if settings.ENVIRONMENT == 'test':
            categories = self.get_mocked_categories()
            return FAQCategoriesProtocol(faq_categories=categories)

        response = await self.get_links()
        extracted_categories = self.extract_categories(response)
        for category in extracted_categories:
            categories.append(FAQCategoryModel(**category))

        return FAQCategoriesProtocol(faq_categories=categories)
