"""
backend.apps.cms.mixins.story_mixin
"""

import json
from typing import Optional, Any, Dict, Tuple, List, Union

from aiohttp import ClientSession, TCPConnector
from _socket import AF_INET

from backend.apps.account.types import LocaleType
from backend.apps.helpdesk.models import (
    FAQCategoryStoryModel,
    FAQCategoryModel,
)
from backend.main import settings
from backend.utils import exceptions
from backend.utils.requests_mocks import (
    STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE,
    STORYBLOK_LINKS_API_RESPONSE,
)


class CMSStoryMixin:
    """
    Helper mixin class to fetch stories from CMS.
    """

    _base_api_url: str = settings.STORYBLOK_API_URL

    async def fetch_story(
        self,
        story_id: Optional[str] = None,
        story_slug: Optional[str] = None,
        headers: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Fetches story from CMS.
        """

        if not any([story_id, story_slug]):
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Story ID or slug must be provided',
            )

        _headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
        if headers:
            _headers.update(headers)
        _params = {
            'token': settings.STORYBLOK_AUTH_TOKEN,
            'version': 'published',
            'language': LocaleType.NL.value.lower(),
        }
        if params:
            _params.update(params)

        if story_id:
            url = f'{self._base_api_url}/{story_id}'
        else:
            url = f'{self._base_api_url}/{story_slug}'

        try:
            async with ClientSession(
                connector=TCPConnector(
                    use_dns_cache=True, family=AF_INET, verify_ssl=False
                ),
            ) as _session:
                async with _session.get(
                    url, headers=_headers, params=_params
                ) as _response:
                    story = await _response.json()
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Failed to fetch story from CMS',
                error_meta={
                    'story_id': story_id,
                    'story_slug': story_slug,
                },
            ) from exc

        return story

    async def fetch_stories(
        self,
        headers: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        page_size: Optional[int] = settings.PAGINATION_DEFAULT_PAGE_SIZE,
    ) -> Tuple[Dict[str, Any], int, int]:
        """
        Fetches multiple stories from CMS.
        """

        _headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
        if headers:
            _headers.update(headers)
        _params = {
            'token': settings.STORYBLOK_AUTH_TOKEN,
            'version': 'published',
        }
        if params:
            _params.update(params)

        try:
            async with ClientSession(
                connector=TCPConnector(
                    use_dns_cache=True, family=AF_INET, verify_ssl=False
                ),
            ) as _session:
                async with _session.get(
                    self._base_api_url, headers=_headers, params=_params
                ) as _response:
                    stories = await _response.json()
                    per_page = _response.headers.get('Per-Page', page_size)
                    total_pages = _response.headers.get('Total', 1)
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text='Failed to fetch stories from CMS',
                error_meta={
                    'params': params,
                },
            ) from exc

        return stories, per_page, total_pages

    def extract_stories(
        self,
        response: Dict[str, Any],
        locale: LocaleType,
        multiple: bool = True,
        use_full_slug: bool = False,
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Parse stories from CMS response and return them as a list (if multiple is True) or a dict.
        """

        _stories = []
        response_stories = (
            response.get('stories', [])
            if multiple
            else [response.get('story')]
        )
        for story in response_stories:
            name = self._extract_story_name(story, locale)
            slug_nl, slug_en = self._extract_story_slugs(story, use_full_slug)
            content = self._extract_story_truncated_content(story, multiple)
            description = story.get('content', {}).get('description')
            _stories.append(
                {
                    'name': name,
                    'truncated_content': content,
                    'description': description,
                    'slug_nl': slug_nl,
                    'slug_en': slug_en,
                    'raw_content': json.dumps(story),
                }
            )
        return _stories if multiple else _stories[0]

    @staticmethod
    def _extract_story_name(story: Dict[str, Any], locale: LocaleType) -> str:
        """
        Extract story name from Storyblok response.
        """

        name = story.get('name')
        if locale == LocaleType.EN and story.get('translated_slugs'):
            try:
                translated_name = story.get('translated_slugs')[0]['name']
                if translated_name:
                    name = translated_name
            except IndexError:
                pass

        return name

    @staticmethod
    def _extract_story_slugs(
        story: Dict[str, Any], use_full_slug: bool
    ) -> Tuple[str, str]:
        """
        Extract story slugs from Storyblok response.
        """

        slug_field = 'default_full_slug' if use_full_slug else 'slug'
        slug_nl = story.get(slug_field)
        slug_en = story.get(slug_field)
        translated_slug = story.get('translated_slugs')[0]['path']
        if translated_slug:
            try:
                slug_en = (
                    translated_slug
                    if use_full_slug
                    else translated_slug.split('/')[-1]
                )
            except IndexError:
                pass

        return slug_nl, slug_en

    @staticmethod
    def _extract_category_slugs(category: Dict[str, Any]) -> Tuple[str, str]:
        """
        Extract category slugs from Storyblok response.
        """

        category_slug_nl = category['slug'].replace('helpdesk/', '')
        try:
            category_slug_en = category.get('alternates', [])[0][
                'translated_slug'
            ].replace('helpdesk/', '')
        except (IndexError, KeyError):
            category_slug_en = category_slug_nl

        return category_slug_nl, category_slug_en

    @staticmethod
    def _extract_story_truncated_content(
        story: Dict[str, Any], multiple: bool
    ) -> str:
        """
        Extract story truncated content from Storyblok response.
        """

        content = ''
        content_blocks = story.get('content', {}).get('block', [])
        for block in content_blocks:
            if block.get('component') == 'markBlock':
                mark_block_component = block.get('markBlock', {})
                if not mark_block_component:
                    continue

                content = f"{mark_block_component.get('html', '')[:550]}..."
                if multiple:
                    content = content.replace('<strong>', '').replace(
                        '</strong>', ''
                    )
                    content = content.replace('<h2', '<p').replace(
                        '</h2>', '</p>'
                    )
                    content = content.replace('<h3', '<p').replace(
                        '</h3>', '</p>'
                    )
                break

        return content

    @staticmethod
    def get_mocked_stories() -> List[FAQCategoryStoryModel]:
        """
        Returns a list of mocked FAQ category stories.
        """

        stories = []
        mocked_stories = STORYBLOK_FAQ_CATEGORY_STORIES_RESPONSE.get(
            'stories'
        )  # nosec
        mocked_story_content = mocked_stories[0].get('content')
        stories.append(
            FAQCategoryStoryModel(
                name=mocked_stories[0].get('name'),
                truncated_content=f"{mocked_story_content['block'][1]['markBlock']['html'][:550]}...",
                slug_nl=mocked_stories[0].get('slug'),
                slug_en=mocked_stories[0].get('slug'),
                raw_content=json.dumps(mocked_stories[0]),
            )
        )
        return stories

    @staticmethod
    def _extract_category_names(category: Dict[str, Any]) -> Tuple[str, str]:
        """
        Extract category names from Storyblok response.
        """

        category_name_nl = category.get('name')
        try:
            category_name_en = category.get('alternates', [])[0]['name']
        except (IndexError, KeyError):
            category_name_en = category_name_nl

        return category_name_nl, category_name_en

    def get_mocked_categories(self) -> List[FAQCategoryModel]:
        """
        Returns a list of mocked FAQ categories
        """

        categories = []
        mocked_categories = STORYBLOK_LINKS_API_RESPONSE['links']
        for category in mocked_categories:
            category_name_nl, category_name_en = self._extract_category_names(
                category
            )
            category_slug_nl, category_slug_en = self._extract_category_slugs(
                category
            )

            categories.append(
                FAQCategoryModel(
                    faq_category_name_nl=category_name_nl,
                    faq_category_name_en=category_name_en,
                    faq_category_slug_en=category_slug_en,
                    faq_category_slug_nl=category_slug_nl,
                )
            )
        return categories

    async def get_links(
        self, page: int = 1, slug: str = 'helpdesk'
    ) -> Dict[str, Any]:
        """
        Get links from Storyblok.
        """

        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
        params = {
            'token': settings.STORYBLOK_AUTH_TOKEN_DRAFT
            if settings.STORYBLOK_SHOW_UNPUBLISHED
            else settings.STORYBLOK_AUTH_TOKEN,
            'version': 'draft'
            if settings.STORYBLOK_SHOW_UNPUBLISHED
            else 'published',
            'starts_with': slug,
            'per_page': 1000,
            'page': page,
        }
        api_url = settings.STORYBLOK_API_URL.replace('/stories', '/links')

        try:
            async with ClientSession(
                connector=TCPConnector(
                    use_dns_cache=True, family=AF_INET, verify_ssl=False
                ),
            ) as _session:
                async with _session.get(
                    api_url, headers=headers, params=params
                ) as _response:
                    response = await _response.json()
        except Exception as exc:
            raise exceptions.FailedServiceCallError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return response

    def extract_categories(
        self,
        response: Dict[str, Any],
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Parse categories from Storyblok response and return them as a list.
        """

        _categories = []
        response_categories = response.get('links', {})
        for category in response_categories.values():
            if not category.get('is_folder', False) or not category.get(
                'parent_id', 1
            ):
                continue

            category_name_nl, category_name_en = self._extract_category_names(
                category
            )
            category_slug_nl, category_slug_en = self._extract_category_slugs(
                category
            )
            _categories.append(
                {
                    'faq_category_name_nl': category_name_nl,
                    'faq_category_name_en': category_name_en,
                    'faq_category_slug_nl': category_slug_nl,
                    'faq_category_slug_en': category_slug_en,
                }
            )
        return _categories
