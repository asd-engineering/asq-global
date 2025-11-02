"""
backend.apps.sitemap.stores.all_locations
"""

from datetime import datetime
from typing import Any, List, Tuple

import dateutil.parser as parser
import pytz

from backend.apps.account.types import LocaleType
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.sitemap.models import SitemapRecord
from backend.apps.sitemap.stores.protocols import StoriesProtocol
from backend.main import settings
from backend.reflow import Flowable


class StoryblokStories(Flowable, CMSStoryMixin):
    """
    ( StoryblokStories ) -> StoriesProtocol
    """

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> StoriesProtocol:  # noqa: C901
        """
        Producing strongly typed output for other step-components
        """

        now = datetime.now(tz=pytz.UTC)
        blog_stories = []
        stories = []

        if not settings.STORYBLOK_AUTH_TOKEN:
            return StoriesProtocol(records=stories)

        page = 1
        paginated_stories, per_page, total = await self.get_blog_stories(
            page=page
        )
        blog_stories.extend(paginated_stories)
        total_pages = total // per_page + 1
        for _page in range(2, total_pages + 1):
            paginated_stories, _, _ = await self.get_blog_stories(page=_page)
            blog_stories.extend(paginated_stories)

        for story in blog_stories:
            last_modified = parser.parse(story.get('published_at'))
            link_nl = f'{settings.SITE_URL}/{story.get("full_slug")}'
            link_en = None
            try:
                translated_slug = story.get('translated_slugs')[0].get('path')
                if translated_slug:
                    link_en = f'{settings.SITE_URL}/{LocaleType.EN.value.lower()}/{translated_slug}'
            except (IndexError, KeyError):
                pass

            stories.append(
                SitemapRecord(
                    link=link_nl,
                    last_modified=last_modified,
                    hreflang=LocaleType.NL.value.lower(),
                )
            )
            if link_en:
                stories.append(
                    SitemapRecord(
                        link=link_en,
                        last_modified=last_modified,
                        hreflang=LocaleType.EN.value.lower(),
                    )
                )

        page = 1
        response = await self.get_links(page)
        helpdesk_stories = response.get('links', {}).values()

        for story in helpdesk_stories:
            link_nl = f'{settings.SITE_URL}/{story.get("slug")}'
            link_en = None
            try:
                translated_slug = story.get('alternates')[0].get(
                    'translated_slug'
                )
                if translated_slug:
                    link_en = f'{settings.SITE_URL}/{LocaleType.EN.value.lower()}/{translated_slug}'
            except (IndexError, KeyError):
                pass

            stories.append(
                SitemapRecord(
                    link=link_nl,
                    last_modified=now,
                    hreflang=LocaleType.NL.value.lower(),
                )
            )
            if link_en:
                stories.append(
                    SitemapRecord(
                        link=link_en,
                        last_modified=now,
                        hreflang=LocaleType.EN.value.lower(),
                    )
                )

        return StoriesProtocol(records=stories)

    async def get_blog_stories(
        self, page: int = 1
    ) -> Tuple[List[Any], int, int]:
        """
        Get stories from Storyblok API
        """

        _paginated_stories = []
        page_size = 100
        cms_response, per_page, total = await self.fetch_stories(
            params={
                'token': settings.STORYBLOK_AUTH_TOKEN,
                'per_page': page_size,
                'page': page,
                'version': 'published',
                'by_slugs': 'blog/*',
            },
            page_size=page_size,
        )
        _paginated_stories = cms_response.get('stories', [])
        return _paginated_stories, int(per_page), int(total)
