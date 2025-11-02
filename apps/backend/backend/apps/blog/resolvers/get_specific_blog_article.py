"""
backend.apps.blog.resolvers.get_specific_blog_article
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.blog.extractors.extracted_blog_article_slug import (
    ExtractedBlogArticleSlug,
)
from backend.apps.blog.extractors.extracted_preview import ExtractedCMSPreview
from backend.apps.blog.stores.specific_blog_article import SpecificBlogArticle
from backend.apps.cms.signals.read import Read
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _specific_blog_article_reading_flow(prefix: str) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_article_slug': ExtractedBlogArticleSlug(),
                'extracted_locale': ExtractedLocale(),
                'extracted_preview': ExtractedCMSPreview(),
                'read': Read(),
                'specific_blog_article': SpecificBlogArticle(prefix=prefix),
            }
        )
        .with_relations(
            {
                'read': [
                    {
                        'specific_blog_article': [
                            'extracted_article_slug',
                            'extracted_preview',
                            'extracted_locale',
                        ]
                    },
                    'extracted_locale',
                ],
            }
        )
    )


@Resolver('Query.get_how_to_article')
@ChainWrapper(read_only=True)
async def resolve_get_how_to_article(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific How To article from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _specific_blog_article_reading_flow(
        prefix='how-to'
    ).resolved(intro)
    return outro.response


@Resolver('Query.get_blog_article')
@ChainWrapper(read_only=True)
async def resolve_get_blog_article(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a specific Blog article from Storyblok CMS.
    """

    intro = kwargs['intro']
    outro = await _specific_blog_article_reading_flow(prefix='blog').resolved(
        intro
    )
    return outro.response
