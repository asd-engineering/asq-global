"""
backend.apps.blog.stores.all_blog_articles
"""

from typing import Any

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.cms.stores.protocols import CMSStoriesProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils.requests_mocks import STORYBLOK_HOW_TO_ARTICLES_RESPONSE


class AllBlogArticles(Flowable, CMSStoryMixin):
    """
    ExtractedPaginationProtocol |
    ExtractedLocaleProtocol -> ( AllBlogArticles ) -> CMSStoriesProtocol
    """

    # Inputs
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_pagination: ExtractedPaginationProtocol

    # State
    _prefix: str

    def __init__(self, prefix: str, *args: Any, **kwargs: Any) -> None:
        """
        Initializing step-component
        """

        self._prefix = prefix
        super().__init__(*args, **kwargs)

    async def output(self) -> CMSStoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        articles = []
        pagination = self._extracted_pagination.pagination
        current_page = pagination.page
        page_size = pagination.size
        locale = self._extracted_locale.locale

        if not settings.STORYBLOK_AUTH_TOKEN:
            return CMSStoriesProtocol(
                stories_nl=articles,
                stories_en=articles,
                per_page=page_size,
                total_pages=1,
            )

        if settings.ENVIRONMENT == 'test':
            mocked_articles = STORYBLOK_HOW_TO_ARTICLES_RESPONSE.get(
                'stories'
            )  # nosec
            return CMSStoriesProtocol(
                stories_nl=mocked_articles,
                stories_en=mocked_articles,
                per_page=page_size,
                total_pages=1,
            )

        cms_response, per_page, total_pages = await self.fetch_stories(
            params={
                'token': settings.STORYBLOK_AUTH_TOKEN_DRAFT
                if settings.STORYBLOK_SHOW_UNPUBLISHED
                else settings.STORYBLOK_AUTH_TOKEN,
                'per_page': page_size,
                'page': current_page,
                'starts_with': f'{"en/" if locale == LocaleType.EN else ""}{self._prefix}/',
                'sort_by': 'content.is_featured,first_published_at:desc',
            },
            page_size=page_size,
        )
        return CMSStoriesProtocol(
            stories_nl=cms_response['stories']
            if locale == LocaleType.NL
            else [],
            stories_en=cms_response['stories']
            if locale == LocaleType.EN
            else [],
            per_page=per_page,
            total_pages=total_pages,
        )
