"""
backend.apps.helpdesk.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.helpdesk.models import (
    FAQCategoryModel,
    FAQCategoryStoryModel,
)


@dataclass
class FAQCategoriesProtocol:
    """
    Step-component output data type
    """

    faq_categories: List[FAQCategoryModel]


@dataclass
class FAQCategoryStoriesProtocol:
    """
    Step-component output data type
    """

    faq_stories: List[FAQCategoryStoryModel]
    total_pages: int
    per_page: int
