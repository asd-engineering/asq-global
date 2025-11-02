"""
backend.apps.space.resolvers.space_working_time
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.signals.space_working_time_listed import (
    SpaceWorkingTimeListed,
)
from backend.apps.space.stores.space_working_time import SpaceWorkingTime
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def space_working_time_listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'space_working_time': SpaceWorkingTime(),
                'space_working_time_listed': SpaceWorkingTimeListed(),
            }
        )
        .with_relations(
            {
                'space_working_time_listed': {
                    'space_working_time': [
                        'db_connected',
                        'extracted_space_id',
                    ]
                }
            }
        )
    )


@Resolver('Space.space_working_time')
@ChainWrapper(read_only=True)
async def resolve_get_space(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning space working time information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await space_working_time_listing_flow(conn).resolved(intro)
    return outro.response
