"""
backend.apps.account.mutations.switch_role_state
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.account_id import AccountId
from backend.apps.account.extractors.extracted_user_role_state import (
    ExtractedUserRoleState,
)
from backend.apps.account.signals.switched import Switched
from backend.apps.account.stores.switched_role_state import SwitchedRoleState
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def switching_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'account_id': AccountId(),
                'db_connected': DBConnector(connection),
                'extracted_user_role_state': ExtractedUserRoleState(),
                'switched': Switched(),
                'switched_role_state': SwitchedRoleState(),
            }
        )
        .with_relations(
            {
                'switched': {
                    'switched_role_state': [
                        'db_connected',
                        'account_id',
                        'extracted_user_role_state',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.switch_user_role_state')
@ChainWrapper
async def switch_user_role_state(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of switching the current user role state
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await switching_flow(conn).resolved(intro)
    return outro.response
