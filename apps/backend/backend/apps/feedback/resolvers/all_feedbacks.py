"""
backend.apps.feedback.resolvers.all_feedbacks
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.feedback.signals.listed import Listed
from backend.apps.feedback.stores.all_feedbacks import AllFeedbacks
from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.utils.graphql_request_context import GraphQLRequestContext


def _listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_feedbacks': AllFeedbacks(),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_feedbacks': 'db_connected',
                }
            }
        )
    )


@Resolver('Query.get_all_feedbacks')
@ChainWrapper(read_only=True)
async def resolve_get_all_feedbacks(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Returning list of all user feedbacks
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _listing(conn).resolved(intro)
    return outro.response
