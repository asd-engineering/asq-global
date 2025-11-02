"""
backend.apps.helpdesk.resolvers.all_faq_category_stories
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.helpdesk.extractors.extracted_faq_category_slug import (
    ExtractedFAQCategorySlug,
)
from backend.apps.helpdesk.signals.listed import ListedStories
from backend.apps.helpdesk.stores.all_faq_category_stories import (
    AllFaqCategoryStories,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _all_category_stories_reading_flow() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_faq_category_stories': AllFaqCategoryStories(),
                'extracted_category_slug': ExtractedFAQCategorySlug(),
                'extracted_locale': ExtractedLocale(),
                'extracted_pagination': ExtractedPagination(),
                'listed': ListedStories(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_faq_category_stories': [
                        'extracted_category_slug',
                        'extracted_locale',
                        'extracted_pagination',
                    ]
                },
            }
        )
    )


@Resolver('Query.get_all_faq_category_stories')
@ChainWrapper(read_only=True)
async def resolve_get_all_faq_category_stories(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning all FAQ stories by the specific category slug from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _all_category_stories_reading_flow().resolved(intro)
    return outro.response
