"""
backend.apps.space_top.mutations.updated_space_top
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.signals.listed import Listed
from backend.apps.space_top.extractors.extracted_space_top_update_fields import (
    ExtractedSpaceTopUpdateFields,
)
from backend.apps.space_top.stores.edited_top_spaces import EditedTopSpaces
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def editing_flow(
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
                'edited_top_spaces': EditedTopSpaces(request=request),
                'extracted_space_top_update_fields': ExtractedSpaceTopUpdateFields(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'edited_top_spaces': [
                        'db_connected',
                        'extracted_space_top_update_fields',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.edit_top_spaces')
@ChainWrapper
async def edit_top_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to edit space tops.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await editing_flow(conn, ctx).resolved(intro)
    return outro.response
