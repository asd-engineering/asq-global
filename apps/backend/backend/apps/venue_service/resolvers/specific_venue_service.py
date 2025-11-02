"""
backend.apps.venue_service.resolvers.specific_venue_service
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.venue_service.signals.read import Read
from backend.apps.venue_service.stores.specific_venue_service import (
    SpecificVenueService,
)
from backend.apps.venue_service.extractors.extracted_venue_service_id import (
    ExtractedVenueServiceId,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


def _specific_venue_service_reading(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """
    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_venue_service_id': ExtractedVenueServiceId(),
                'read': Read(),
                'specific_venue_service': SpecificVenueService(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_venue_service': [
                        'db_connected',
                        'extracted_venue_service_id',
                    ]
                }
            }
        )
    )


@Resolver('SpaceServiceBalance.venue_service')
@ChainWrapper(read_only=True)
async def resolve_specific_venue_service(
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

    outro = await _specific_venue_service_reading(conn).resolved(intro)
    return outro.response
