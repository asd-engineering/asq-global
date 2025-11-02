"""
backend.apps.space_service.mutations.bulk_create_space_services
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space_service.extractors.extracted_space_services import (
    ExtractedSpaceServices,
)
from backend.apps.space_service.signals.bulk_created import BulkCreated
from backend.apps.space_service.stores.bulk_created_space_services import (
    BulkCreatedSpaceServices,
)
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def bulk_creating_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """
    return (
        Reflow()
        .with_components(
            {
                'bulk_created_space_services': BulkCreatedSpaceServices(),
                'bulk_created': BulkCreated(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'extracted_space_services': ExtractedSpaceServices(),
            }
        )
        .with_relations(
            {
                'bulk_created': {
                    'bulk_created_space_services': [
                        'db_connected',
                        'extracted_space_id',
                        'extracted_venue_id',
                        'extracted_space_services',
                    ]
                },
            }
        )
    )


@Resolver('Mutation.bulk_create_space_services')
@ChainWrapper
async def bulk_create_space_services(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of creating new space categories.
    """

    space_id = ctx.get('space_id')
    venue_id = ctx.get('venue_id')
    conn = kwargs['conn']
    intro = kwargs['intro']
    intro.context.update({'space_id': space_id, 'venue_id': venue_id})

    outro = await bulk_creating_flow(conn).resolved(intro)
    return outro.response
