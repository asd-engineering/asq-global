"""
backend.apps.coc.resolvers.get_companies
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.coc.extractors.extracted_company_name import (
    ExtractedCompanyName,
)
from backend.apps.coc.signals.listed import Listed
from backend.apps.coc.stores.matching_kvk_companies import MatchingKvKCompany
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _get_companies_listing() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_company_name': ExtractedCompanyName(),
                'listed': Listed(),
                'matching_kvk_companies': MatchingKvKCompany(),
            }
        )
        .with_relations(
            {'listed': {'matching_kvk_companies': ['extracted_company_name']}}
        )
    )


@Resolver('Query.get_companies')
@ChainWrapper(read_only=True)
async def resolve_company_names(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning matching companies from KvK API.
    """

    intro = kwargs['intro']

    outro = await _get_companies_listing().resolved(intro)
    return outro.response
