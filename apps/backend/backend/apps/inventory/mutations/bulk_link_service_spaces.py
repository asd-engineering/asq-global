"""
backend.apps.inventory.mutations.bulk_link_service_spaces
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.reflow import Reflow
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.inventory.signals.inventory_services_listed import (
    InventoryServicesListed,
)
from backend.apps.inventory.stores.bulk_linked_space_services import (
    BulkLinkedSpaceServices,
)
from backend.apps.label.extractors.extracted_label_id import ExtractedLabelId
from backend.apps.inventory.extractors.extracted_inventory_service import (
    ExtractedInventoryService,
)
from backend.apps.space.extractors.extracted_space_ids import ExtractedSpaceIds
from backend.apps.venue_service.stores.ensured_venue_service_id import (
    EnsuredVenueServiceId,
)
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.apps.system_service.extractors.extracted_system_service_id import (
    ExtractedSystemServiceId,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


def _bulk_linking_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'bulk_linked_space_services': BulkLinkedSpaceServices(),
                'db_connected': DBConnector(connection),
                'ensured_venue_service_id': EnsuredVenueServiceId(),
                'extracted_inventory_service': ExtractedInventoryService(),
                'extracted_label_id': ExtractedLabelId(),
                'extracted_space_ids': ExtractedSpaceIds(),
                'extracted_system_service_id': ExtractedSystemServiceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'inventory_services_listed': InventoryServicesListed(),
            }
        )
        .with_relations(
            {
                'inventory_services_listed': {
                    'bulk_linked_space_services': [
                        'db_connected',
                        'extracted_label_id',
                        'extracted_inventory_service',
                        'extracted_space_ids',
                        {
                            'ensured_venue_service_id': [
                                'db_connected',
                                'extracted_venue_id',
                                'extracted_system_service_id',
                            ],
                        },
                    ]
                },
            }
        )
    )


@Resolver('Mutation.inventory_bulk_spaces_linking')
@ChainWrapper
async def inventory_bulk_spaces_linking(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of linking the venue service to venue spaces
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _bulk_linking_flow(conn).resolved(intro)
    return outro.response
