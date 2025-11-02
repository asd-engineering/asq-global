"""
backend.apps.helpdesk.stores.all_faq_category_stories
"""

from backend.apps.account.types import LocaleType
from backend.apps.base.extractors.protocols import (
    ExtractedPaginationProtocol,
    ExtractedLocaleProtocol,
)
from backend.apps.cms.mixins.story_mixin import CMSStoryMixin
from backend.apps.cms.stores.protocols import CMSStoriesProtocol
from backend.apps.helpdesk.extractors.protocols import (
    ExtractedFAQCategorySlugProtocol,
    ExtractedSearchTermProtocol,
)
from backend.apps.helpdesk.models import FAQCategoryStoryModel
from backend.apps.helpdesk.stores.protocols import FAQCategoryStoriesProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils.requests_mocks import (
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
)


class AllFaqCategoryStories(Flowable, CMSStoryMixin):
    """
    ExtractedPaginationProtocol |
    ExtractedLocaleProtocol |
    ExtractedFAQCategorySlugProtocol -> ( AllFaqCategoryStories ) -> FAQCategoryStoriesProtocol
    """

    # Inputs
    _extracted_faq_category_slug: ExtractedFAQCategorySlugProtocol
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_pagination: ExtractedPaginationProtocol

    async def output(self) -> FAQCategoryStoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        stories = []
        pagination = self._extracted_pagination.pagination
        current_page = pagination.page
        page_size = pagination.size
        locale = self._extracted_locale.locale

        if not settings.STORYBLOK_AUTH_TOKEN:
            return FAQCategoryStoriesProtocol(
                faq_stories=stories,
                per_page=page_size,
                total_pages=1,
            )

        if settings.ENVIRONMENT == 'test':
            stories = self.get_mocked_stories()
            return FAQCategoryStoriesProtocol(
                faq_stories=stories,
                per_page=page_size,
                total_pages=1,
            )

        category_slug = self._extracted_faq_category_slug.slug
        cms_response, per_page, total_pages = await self.fetch_stories(
            params={
                'token': settings.STORYBLOK_AUTH_TOKEN_DRAFT
                if settings.STORYBLOK_SHOW_UNPUBLISHED
                else settings.STORYBLOK_AUTH_TOKEN,
                'per_page': page_size,
                'page': current_page,
                'starts_with': f'{"en/" if locale == LocaleType.EN else ""}helpdesk/{category_slug}/',
                'sort_by': 'content.is_featured,first_published_at:desc',
            },
            page_size=page_size,
        )

        extracted_stories = self.extract_stories(
            response=cms_response,
            locale=locale,
            multiple=True,
            use_full_slug=False,
        )
        for story in extracted_stories:
            stories.append(FAQCategoryStoryModel(**story))
        return FAQCategoryStoriesProtocol(
            faq_stories=stories,
            per_page=per_page,
            total_pages=total_pages,
        )


class FoundHelpdeskStories(Flowable, CMSStoryMixin):
    """
    ExtractedLocaleProtocol |
    ExtractedSearchTermProtocol -> ( FoundHelpdeskStories ) -> CMSStoriesProtocol
    """

    # Inputs
    _extracted_locale: ExtractedLocaleProtocol
    _extracted_search_term: ExtractedSearchTermProtocol

    async def output(self) -> CMSStoriesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        locale = self._extracted_locale.locale

        if not settings.STORYBLOK_AUTH_TOKEN:
            return CMSStoriesProtocol(
                stories_nl=[],
                stories_en=[],
                per_page=1,
                total_pages=1,
            )

        if settings.ENVIRONMENT == 'test':
            mocked_stories = STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE['stories']
            return CMSStoriesProtocol(
                stories_nl=mocked_stories,
                stories_en=mocked_stories,
                per_page=20,
                total_pages=1,
            )

        search_term = self._extracted_search_term.search_term
        cms_response, _, _ = await self.fetch_stories(
            params={
                'token': settings.STORYBLOK_AUTH_TOKEN_DRAFT
                if settings.STORYBLOK_SHOW_UNPUBLISHED
                else settings.STORYBLOK_AUTH_TOKEN,
                'starts_with': f'{"en/" if locale == LocaleType.EN else ""}helpdesk',
                'sort_by': 'content.is_featured,first_published_at:desc',
                'search_term': search_term,
            },
            page_size=100,
        )
        return CMSStoriesProtocol(
            stories_nl=cms_response['stories']
            if locale == LocaleType.NL
            else [],
            stories_en=cms_response['stories']
            if locale == LocaleType.EN
            else [],
            per_page=100,
            total_pages=1,
        )
