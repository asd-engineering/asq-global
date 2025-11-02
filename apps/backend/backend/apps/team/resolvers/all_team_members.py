"""
backend.apps.team.resolvers.all_team_members
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.signals.listed import Listed
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.team.stores.all_team_members import AllTeamMembers
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def all_team_members_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_team_members': AllTeamMembers(request=request),
                'db_connected': DBConnector(connection),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_team_members': 'db_connected',
                }
            }
        )
    )


@Resolver('Query.all_team_members')
@ChainWrapper(read_only=True)
async def all_team_members(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver for returning team members
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await all_team_members_flow(conn, ctx).resolved(intro)
    return outro.response
