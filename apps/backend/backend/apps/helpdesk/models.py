"""
backend.apps.helpdesk.models
"""

from typing import Optional

from pydantic import BaseModel


class FAQCategoryModel(BaseModel):
    """
    FAQ category validation model
    """

    faq_category_name_nl: str
    faq_category_name_en: str
    faq_category_slug_en: str
    faq_category_slug_nl: str


class FAQCategoryStoryModel(BaseModel):
    """
    FAQ category story validation model
    """

    name: str
    truncated_content: str
    description: Optional[str] = None
    slug_en: str
    slug_nl: str
    raw_content: str
