"""
backend.apps.helpdesk.extractors.extracted_faq_category_slug
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedFAQCategorySlugProtocol,
)
from backend.reflow import Flowable


class ExtractedFAQCategorySlug(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedFAQCategorySlug
    ) -> ExtractedFAQCategorySlugProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedFAQCategorySlugProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        slug = (
            request.get('category_slug')
            or context.get('category_slug')
            or request.get('input', {}).get('category_slug')
        )
        return ExtractedFAQCategorySlugProtocol(slug=slug)
