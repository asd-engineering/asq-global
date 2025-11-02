"""
backend.apps.helpdesk.stores.specific_helpdesk_story
"""

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedLocaleProtocol,
)
from backend.apps.blog.extractors.protocols import ExtractedCMSPreviewProtocol
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedFAQStorySlugProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.requests_mocks import (
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
)


class SpecificHelpdeskStory(Flowable, CMSStoryMixin):
    """
    ExtractedLocaleProtocol |
    ExtractedFAQStorySlugProtocol |
    ExtractedCMSPreviewProtocol -> ( SpecificHelpdeskStory ) -> CMSStoryProtocol
    """

    # Inputs
    _extracted_faq_story_slug: ExtractedFAQStorySlugProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_preview: ExtractedCMSPreviewProtocol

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
            mocked_story = STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories'][
                0
            ]
            return CMSStoryProtocol(
                story_nl=mocked_story,
                story_en=mocked_story,
            )

        story_slug = self._extracted_faq_story_slug.slug
        story = await self.fetch_story(
            story_slug=f'/helpdesk/{story_slug}',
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
