"""
backend.apps.helpdesk.resolvers.all_faq_categories
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.helpdesk.signals.listed import Listed
from backend.apps.helpdesk.stores.all_faq_categories import AllFaqCategories
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _all_categories_reading_flow() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_faq_categories': AllFaqCategories(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': 'all_faq_categories',
            }
        )
    )


@Resolver('Query.get_all_faq_categories')
@ChainWrapper(read_only=True)
async def resolve_get_all_faq_categories(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning all FAQ categories from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _all_categories_reading_flow().resolved(intro)
    return outro.response
