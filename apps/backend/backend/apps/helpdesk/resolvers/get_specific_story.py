"""
backend.apps.helpdesk.resolvers.get_specific_story
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.blog.extractors.extracted_preview import ExtractedCMSPreview
from backend.apps.cms.signals.read import Read
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.helpdesk.extractors.extracted_faq_story_slug import (
    ExtractedFAQStorySlug,
)
from backend.apps.helpdesk.stores.specific_helpdesk_story import (
    SpecificHelpdeskStory,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _specific_helpdesk_story_reading_flow() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_story_slug': ExtractedFAQStorySlug(),
                'extracted_locale': ExtractedLocale(),
                'extracted_preview': ExtractedCMSPreview(),
                'read': Read(),
                'specific_helpdesk_story': SpecificHelpdeskStory(),
            }
        )
        .with_relations(
            {
                'read': [
                    {
                        'specific_helpdesk_story': [
                            'extracted_story_slug',
                            'extracted_locale',
                            'extracted_preview',
                        ]
                    },
                    'extracted_locale',
                ],
            }
        )
    )


@Resolver('Query.get_helpdesk_story')
@ChainWrapper(read_only=True)
async def resolve_get_helpdesk_story(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific Helpdesk story from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _specific_helpdesk_story_reading_flow().resolved(intro)
    return outro.response
