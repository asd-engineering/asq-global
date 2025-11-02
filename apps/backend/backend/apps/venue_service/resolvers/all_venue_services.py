"""
backend.apps.venue_service.resolvers.all_venue_services
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.apps.venue_service.signals.listed import Listed
from backend.apps.venue_service.stores.all_venue_services import (
    AllVenueServices,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


def _venue_services_listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_venue_services': AllVenueServices(),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_venue_services': [
                        'db_connected',
                        'extracted_venue_id',
                    ]
                }
            }
        )
    )


@Resolver('Venue.venue_services')
@Resolver('Query.venue_services')
@ChainWrapper(read_only=True)
async def resolve_all_venue_services(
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

    outro = await _venue_services_listing(conn).resolved(intro)
    return outro.response
