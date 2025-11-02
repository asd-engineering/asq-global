"""
backend.apps.blog.extractors.extracted_blog_article_slug
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.blog.extractors.protocols import (
    ExtractedBlogArticleSlugProtocol,
)
from backend.reflow import Flowable


class ExtractedBlogArticleSlug(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBlogArticleSlug
    ) -> ExtractedBlogArticleSlugProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBlogArticleSlugProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        slug = (
            request.get('article_slug')
            or context.get('article_slug')
            or request.get('input', {}).get('article_slug')
        )
        return ExtractedBlogArticleSlugProtocol(slug=slug)
