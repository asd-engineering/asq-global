"""
backend.apps.space_service.resolvers.all_space_services
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space_service.stores.all_space_services import (
    AllSpaceServices,
)
from backend.apps.space_service.signals.listed import ListedAllSpaceServices
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def space_facilities_listing_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                # GQL query is used only for public pages so the prices must be advertised
                'all_space_services': AllSpaceServices(
                    only_advertised_prices=True
                ),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'listed': ListedAllSpaceServices(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_space_services': [
                        'db_connected',
                        'extracted_space_id',
                    ]
                },
            }
        )
    )


@Resolver('Space.space_services')
@ChainWrapper(read_only=True)
async def resolve_all_space_services(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all space services.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await space_facilities_listing_flow(conn).resolved(intro)
    return outro.response
