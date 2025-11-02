"""
backend.apps.cms.stores.published_cms_story
"""

import contextlib

from backend.apps.account.types import LocaleType
from backend.apps.cms.extractors.protocols import (
    ExtractedCMSWebhookDataProtocol,
)
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.main import settings
from backend.reflow import Flowable


class PublishedCMSStory(Flowable, CMSStoryMixin):
    """
    ExtractedCMSWebhookDataProtocol -> ( PublishedCMSStory ) -> CMSStoryProtocol
    """

    # Inputs
    _extracted_cms_webhook_data: ExtractedCMSWebhookDataProtocol

    async def output(self) -> CMSStoryProtocol:
        """
        Producing strongly typed output for other step-components
        """

        story_id = self._extracted_cms_webhook_data.cms_webhook_data.get(
            'story_id'
        )
        full_slug = self._extracted_cms_webhook_data.cms_webhook_data.get(
            'full_slug'
        )
        if not all([story_id, full_slug, settings.STORYBLOK_AUTH_TOKEN]):
            return CMSStoryProtocol(story_nl=None, story_en=None)

        if full_slug not in ['home', 'blocks/footer', 'about-us', 'vendor']:
            return CMSStoryProtocol(story_nl=None, story_en=None)

        story_nl = None
        story_en = None
        for locale in [LocaleType.EN, LocaleType.NL]:
            with contextlib.suppress(
                Exception
            ):  # any exceptions are ignored, always return 200 OK from webhook
                if locale == LocaleType.EN:
                    story_en = await self.fetch_story(
                        story_id=story_id,
                        params={
                            'language': locale.value.lower(),
                        },
                    )
                else:
                    story_nl = await self.fetch_story(
                        story_id=story_id,
                        params={
                            'language': locale.value.lower(),
                        },
                    )
        else:
            return CMSStoryProtocol(story_nl=story_nl, story_en=story_en)
