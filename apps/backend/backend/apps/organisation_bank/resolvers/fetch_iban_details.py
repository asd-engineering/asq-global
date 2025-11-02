"""
backend.apps.organisation_bank.resolvers.fetch_iban_details
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.organisation_bank.signals.checked_bank_data import (
    CheckedBankData,
)
from backend.apps.organisation_bank.stores.fetched_iban_details import (
    FetchedIbanDetails,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def fetch_iban_details_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'checked': CheckedBankData(),
                'db_connected': DBConnector(connection),
                'fetched_iban_details': FetchedIbanDetails(request=request),
            }
        )
        .with_relations(
            {
                'checked': {
                    'fetched_iban_details': 'db_connected',
                }
            }
        )
    )


@Resolver('Query.fetch_iban_details')
@ChainWrapper
async def fetch_iban_details(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Fetch IBAN details from Bluem API
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await fetch_iban_details_flow(conn, ctx).resolved(intro)
    return outro.response
