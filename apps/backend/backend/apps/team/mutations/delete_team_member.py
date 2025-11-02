"""
backend.apps.team.mutations.delete_team_member
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.signals.listed import Listed
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.team.extractors.extracted_email import ExtractedEmail
from backend.apps.team.stores.removed_team_member import RemovedTeamMember
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def delete_team_member_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_email': ExtractedEmail(),
                'listed': Listed(),
                'removed_team_member': RemovedTeamMember(request=request),
            }
        )
        .with_relations(
            {
                'listed': {
                    'removed_team_member': [
                        'db_connected',
                        'extracted_email',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.delete_team_member')
@ChainWrapper
async def delete_team_member(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to delete team member.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await delete_team_member_flow(conn, ctx).resolved(intro)
    return outro.response
