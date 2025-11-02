"""
backend.apps.calendar.resolvers.space_calendars
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.calendar.signals.listed import Listed
from backend.apps.calendar.stores.all_calendars import AllSpaceCalendars
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _space_calendars_listing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_space_calendars': AllSpaceCalendars(request=request),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_space_calendars': [
                        'db_connected',
                        'extracted_space_id',
                    ]
                },
            }
        )
    )


@Resolver('Space.space_calendars')
@ChainWrapper(read_only=True)
async def resolve_space_calendars(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a list of synchronized space calendars
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _space_calendars_listing_flow(conn, ctx).resolved(intro)
    return outro.response
