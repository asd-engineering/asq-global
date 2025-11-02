"""
backend.apps.venue.resolvers.specific_venue
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.venue.signals.read import Read
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.apps.venue.stores.specific_venue import SpecificVenueById
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'read': Read(),
                'specific_venue': SpecificVenueById(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_venue': [
                        'db_connected',
                        'extracted_venue_id',
                    ]
                }
            }
        )
    )


@Resolver('Query.specific_venue')
@Resolver('Space.venue')
@ChainWrapper(read_only=True)
async def resolve_get_venue(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning venue information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_flow(conn).resolved(intro)
    return outro.response
