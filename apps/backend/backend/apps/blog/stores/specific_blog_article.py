"""
backend.apps.blog.stores.specific_blog_article
"""

from typing import Any

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedLocaleProtocol,
)
from backend.apps.blog.extractors.protocols import (
    ExtractedBlogArticleSlugProtocol,
    ExtractedCMSPreviewProtocol,
)
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import (
    STORYBLOK_HOW_TO_ARTICLES_RESPONSE,
)


class SpecificBlogArticle(Flowable, CMSStoryMixin):
    """
    ExtractedLocaleProtocol |
    ExtractedBlogArticleSlugProtocol |
    ExtractedCMSPreviewProtocol -> ( SpecificBlogArticle ) -> CMSStoryProtocol
    """

    # Inputs
    _extracted_blog_article_slug: ExtractedBlogArticleSlugProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_preview: ExtractedCMSPreviewProtocol

    # State
    _prefix: str

    def __init__(self, prefix: str, *args: Any, **kwargs: Any):
        """
        Constructor of step-component
        """

        self._prefix = prefix
        super().__init__(*args, **kwargs)

    async def output(self) -> CMSStoryProtocol:
        """
        Producing strongly typed output for other step-components
        """

        locale = self._extracted_locale.locale
        preview = self._extracted_preview.preview

        if not settings.STORYBLOK_AUTH_TOKEN:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_text='Storyblok auth token not found',
            )

        if settings.ENVIRONMENT == 'test':
            mocked_story = STORYBLOK_HOW_TO_ARTICLES_RESPONSE.get(  # nosec
                'stories'
            )[0]
            return CMSStoryProtocol(
                story_nl=mocked_story,
                story_en=mocked_story,
            )

        article_slug = self._extracted_blog_article_slug.slug

        slug = f'{self._prefix}/{article_slug}'
        story = await self.fetch_story(
            story_slug=slug,
            params={
                'token': settings.STORYBLOK_AUTH_TOKEN_DRAFT
                if (settings.STORYBLOK_SHOW_UNPUBLISHED or preview)
                else settings.STORYBLOK_AUTH_TOKEN,
                'version': 'draft'
                if (settings.STORYBLOK_SHOW_UNPUBLISHED or preview)
                else 'published',
                'language': locale.value.lower(),
            },
        )

        return CMSStoryProtocol(
            story_nl=story if locale == LocaleType.NL else None,
            story_en=story if locale == LocaleType.EN else None,
        )
