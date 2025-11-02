"""
backend.apps.space_configuration.mutations.bulk_create_space_configurations
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space_configuration.extractors.extracted_space_configuration_fields import (
    ExtractedSpaceConfigurationFields,
)
from backend.apps.space_configuration.signals.bulk_created import BulkCreated
from backend.apps.space_configuration.stores.bulk_created_space_configurations import (
    BulkCreatedSpaceConfigurations,
)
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
                'bulk_created': BulkCreated(),
                'bulk_created_space_configurations': BulkCreatedSpaceConfigurations(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_space_configurations_fields': ExtractedSpaceConfigurationFields(),
            }
        )
        .with_relations(
            {
                'bulk_created': {
                    'bulk_created_space_configurations': [
                        'db_connected',
                        'extracted_space_id',
                        'extracted_space_configurations_fields',
                        {
                            'extracted_space_configurations_fields': [
                                'db_connected',
                                'extracted_space_id',
                            ]
                        },
                    ],
                }
            }
        )
    )


@Resolver('Mutation.bulk_create_space_configurations')
@ChainWrapper
async def bulk_create_space_configurations(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of creating new space configurations.
    """

    space_id = ctx.get('space_id')
    conn = kwargs['conn']
    intro = kwargs['intro']
    intro.context.update({'space_id': space_id})

    outro = await bulk_creating_flow(conn).resolved(intro)
    return outro.response
