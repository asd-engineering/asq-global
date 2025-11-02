"""
backend.apps.space.resolvers.certain_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.signals.listed import Listed
from backend.apps.space.stores.spaces import SpacesById
from backend.apps.space.extractors.extracted_space_ids import ExtractedSpaceIds
from backend.utils.graphql_request_context import GraphQLRequestContext


def _certain_spaces_listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_space_ids': ExtractedSpaceIds(),
                'listed': Listed(),
                'spaces_by_id': SpacesById(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'spaces_by_id': ['db_connected', 'extracted_space_ids']
                }
            }
        )
    )


@Resolver('InventoryService.related_spaces')
@ChainWrapper(read_only=True)
async def resolve_certain_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning list of the venue services
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _certain_spaces_listing(conn).resolved(intro)
    return outro.response
