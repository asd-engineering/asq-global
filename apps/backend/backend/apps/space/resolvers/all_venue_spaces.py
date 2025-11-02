"""
backend.apps.space.resolvers.all_venue_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.extractors.extracted_venue_spaces_request import (
    ExtractedVenueSpacesRequest,
)
from backend.apps.space.signals.listed import Listed
from backend.apps.space.stores.spaces import AllVenueSpaces
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def venue_spaces_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """
    return (
        Reflow()
        .with_components(
            {
                'all_venue_spaces': AllVenueSpaces(request=request),
                'db_connected': DBConnector(connection),
                'extracted_venue_spaces_request': ExtractedVenueSpacesRequest(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_venue_spaces': [
                        'db_connected',
                        'extracted_venue_spaces_request',
                    ]
                },
            }
        )
    )


@Resolver('Venue.venue_spaces')
@ChainWrapper(read_only=True)
async def venue_spaces(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all venue spaces.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await venue_spaces_flow(conn, ctx).resolved(intro)
    return outro.response
