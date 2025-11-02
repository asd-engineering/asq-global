"""
backend.apps.helpdesk.resolvers.search_helpdesk_stories
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.cms.signals.listed import Listed
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.helpdesk.extractors.extracted_search_term import (
    ExtractedSearchTerm,
)

# from backend.apps.helpdesk.signals.listed import ListedStories
from backend.apps.helpdesk.stores.all_faq_category_stories import (
    FoundHelpdeskStories,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _stories_search_flow() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_locale': ExtractedLocale(),
                'extracted_search_term': ExtractedSearchTerm(),
                'found_stories': FoundHelpdeskStories(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': [
                    {
                        'found_stories': [
                            'extracted_search_term',
                            'extracted_locale',
                        ]
                    },
                    'extracted_locale',
                ],
            }
        )
    )


@Resolver('Query.search_helpdesk_stories')
@ChainWrapper(read_only=True)
async def resolve_search_helpdesk_stories(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning all Helpdesk stories from Storyblok CMS matching the search term.
    """

    intro = kwargs['intro']
    outro = await _stories_search_flow().resolved(intro)
    return outro.response
