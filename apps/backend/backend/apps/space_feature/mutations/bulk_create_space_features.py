"""
backend.apps.space_feature.mutations.bulk_create_space_features
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.feature.extractors.extracted_feature_ids import (
    ExtractedFeatureIds,
)
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space_feature.signals.bulk_created import BulkCreated
from backend.apps.space_feature.stores.bulk_created_space_features import (
    BulkCreatedSpaceFeatures,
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
                'bulk_created_space_features': BulkCreatedSpaceFeatures(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_feature_ids': ExtractedFeatureIds(),
            }
        )
        .with_relations(
            {
                'bulk_created': {
                    'bulk_created_space_features': [
                        'db_connected',
                        'extracted_space_id',
                        'extracted_feature_ids',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.bulk_create_space_features')
@ChainWrapper
async def bulk_create_space_features(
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
    conn = kwargs['conn']
    intro = kwargs['intro']
    intro.context.update({'space_id': space_id})

    outro = await bulk_creating_flow(conn).resolved(intro)
    return outro.response
