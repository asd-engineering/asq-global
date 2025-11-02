"""
backend.apps.cms.stores.specific_cms_story
"""

from typing import Any

from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.cms.stores.protocols import CMSStoryProtocol
from backend.reflow import Flowable


class SpecificCachedCMSStory(Flowable, CacheMixin):
    """
    ( SpecificCachedCMSStory ) -> CMSStoryProtocol
    """

    # State
    _slug: str

    def __init__(self, slug: str, *args: Any, **kwargs: Any):
        """
        Constructor of step-component
        """

        self._slug = slug
        super().__init__(*args, **kwargs)

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> CMSStoryProtocol:
        """
        Producing strongly typed output for other step-components
        """

        cache = self._request.app['redis']
        key = f'cms_story:{self._slug}'

        story = await self.get_cached_result(cache, key) or {}
        return CMSStoryProtocol(
            story_nl=story.get('nl'), story_en=story.get('en')
        )
