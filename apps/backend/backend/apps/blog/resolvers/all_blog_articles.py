"""
backend.apps.blog.resolvers.all_blog_articles
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.blog.stores.all_blog_articles import AllBlogArticles
from backend.apps.cms.signals.listed import Listed
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _all_blog_articles_reading_flow(prefix: str) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_blog_articles': AllBlogArticles(prefix=prefix),
                'extracted_locale': ExtractedLocale(),
                'extracted_pagination': ExtractedPagination(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': [
                    {
                        'all_blog_articles': [
                            'extracted_locale',
                            'extracted_pagination',
                        ]
                    },
                    'extracted_locale',
                ],
            }
        )
    )


@Resolver('Query.get_all_how_to_articles')
@ChainWrapper(read_only=True)
async def resolve_get_all_how_to_articles(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning all How To articles from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _all_blog_articles_reading_flow(prefix='how-to').resolved(
        intro
    )
    return outro.response


@Resolver('Query.get_all_blog_articles')
@ChainWrapper(read_only=True)
async def resolve_get_all_blog_articles(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning all Blog articles from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _all_blog_articles_reading_flow(prefix='blog').resolved(
        intro
    )
    return outro.response
