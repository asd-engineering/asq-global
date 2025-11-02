"""
backend.apps.invoice.resolvers.all_user_history
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.invoice.signals.user_financial_history_listed import (
    UserFinancialHistoryListed,
)
from backend.apps.invoice.stores.all_invoices import FinanceHistory
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def all_user_financial_history_listing(
    connection: PoolConnectionProxy,
    request: GraphQLRequestContext,
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'finance_history': FinanceHistory(request=request),
                'listed': UserFinancialHistoryListed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'finance_history': 'db_connected',
                }
            }
        )
    )


@Resolver('Query.all_finance_history')
@ChainWrapper(read_only=True)
async def all_finance_history(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Get all finance history for the provided user.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await all_user_financial_history_listing(conn, ctx).resolved(intro)
    return outro.response
