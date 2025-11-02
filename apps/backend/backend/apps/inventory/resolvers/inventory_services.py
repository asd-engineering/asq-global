"""
backend.apps.inventory.resolvers.inventory_services
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.inventory.signals.inventory_services_listed import (
    InventoryServicesListed,
)
from backend.apps.inventory.stores.all_inventory_services import (
    AllInventoryServices,
)
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _inventory_services_listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_inventory_services': AllInventoryServices(),
                'db_connected': DBConnector(connection),
                'extracted_pagination': ExtractedPagination(),
                'extracted_venue_id': ExtractedVenueId(),
                'inventory_services_listed': InventoryServicesListed(),
            }
        )
        .with_relations(
            {
                'inventory_services_listed': {
                    'all_inventory_services': [
                        'db_connected',
                        'extracted_venue_id',
                        'extracted_pagination',
                    ]
                }
            }
        )
    )


@Resolver('Query.inventory_services')
@ChainWrapper(read_only=True)
async def resolve_inventory_services(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning list of the inventory services
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _inventory_services_listing(conn).resolved(intro)
    return outro.response
