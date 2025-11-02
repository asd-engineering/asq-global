"""
backend.apps.helpdesk.extractors.extracted_faq_story_slug
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedFAQStorySlugProtocol,
)
from backend.reflow import Flowable


class ExtractedFAQStorySlug(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedFAQStorySlug
    ) -> ExtractedFAQStorySlugProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedFAQStorySlugProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        slug = (
            request.get('story_slug')
            or context.get('story_slug')
            or request.get('input', {}).get('story_slug')
        )
        return ExtractedFAQStorySlugProtocol(slug=slug)
