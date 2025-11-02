"""
backend.apps.cms.resolvers.get_home_page_content
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.cms.signals.read import Read
from backend.apps.cms.stores.specific_cms_story import SpecificCachedCMSStory
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _page_content_reading_flow(
    request: GraphQLRequestContext, slug: str
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_locale': ExtractedLocale(),
                'read': Read(),
                'specific_cms_story': SpecificCachedCMSStory(
                    request=request, slug=slug
                ),
            }
        )
        .with_relations(
            {
                'read': [
                    'extracted_locale',
                    'specific_cms_story',
                ]
            }
        )
    )


@Resolver('Query.get_home_page_cms_content')
@ChainWrapper(read_only=True)
async def resolve_get_home_page_cms_content(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a home page content from CMS.
    """

    intro = kwargs['intro']
    outro = await _page_content_reading_flow(
        request=ctx, slug='home'
    ).resolved(intro)
    return outro.response


@Resolver('Query.get_footer_cms_content')
@ChainWrapper(read_only=True)
async def resolve_get_footer_cms_content(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a footer content from CMS.
    """

    intro = kwargs['intro']
    outro = await _page_content_reading_flow(
        request=ctx, slug='blocks/footer'
    ).resolved(intro)
    return outro.response


@Resolver('Query.get_home_vendor_cms_content')
@ChainWrapper(read_only=True)
async def resolve_get_home_vendor_cms_content(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning a home vendor page content from CMS.
    """

    intro = kwargs['intro']
    outro = await _page_content_reading_flow(
        request=ctx, slug='vendor'
    ).resolved(intro)
    return outro.response


@Resolver('Query.get_about_us_cms_content')
@ChainWrapper(read_only=True)
async def resolve_get_about_us_cms_content(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning an about us page content from CMS.
    """

    intro = kwargs['intro']
    outro = await _page_content_reading_flow(
        request=ctx, slug='about-us'
    ).resolved(intro)
    return outro.response
