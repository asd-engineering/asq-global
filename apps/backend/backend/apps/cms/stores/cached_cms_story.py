"""
backend.apps.cms.stores.cached_cms_story
"""

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.cms.extractors.protocols import (
    ExtractedCMSWebhookDataProtocol,
)
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.reflow import Flowable


class CachedCMSStory(Flowable, CacheMixin):
    """
    ExtractedCMSWebhookDataProtocol |
    CMSStoryProtocol -> ( CachedCMSStory ) -> CMSStoryProtocol
    """

    # Inputs
    _extracted_cms_webhook_data: ExtractedCMSWebhookDataProtocol
    _story: CMSStoryProtocol

    async def output(self) -> CMSStoryProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        story_nl = self._story.story_nl
        story_en = self._story.story_en
        full_slug = self._extracted_cms_webhook_data.cms_webhook_data.get(
            'full_slug'
        )

        if not all([cache, story_nl, story_en]):
            return CMSStoryProtocol(story_nl=None, story_en=None)

        cache_key = f'cms_story:{full_slug}'
        await self.cache_result(
            cache=cache,
            key=cache_key,
            target={
                'nl': story_nl,
                'en': story_en,
            },
            ttl=2_592_000,  # 1 month (30 days)
        )

        return self._story
