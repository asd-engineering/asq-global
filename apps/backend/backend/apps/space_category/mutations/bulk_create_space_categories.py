"""
backend.apps.space_category.mutations.bulk_create_space_categories
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space_category.extractors.extracted_space_categories_fields import (
    ExtractedSpaceCategoriesFields,
)
from backend.apps.space_category.signals.bulk_created import BulkCreated
from backend.apps.space_category.stores.bulk_created_space_categories import (
    BulkCreatedSpaceCategories,
)
from backend.apps.space_category.validators.valid_space_categories_fields import (
    ValidSpaceCategoriesFields,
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
                'bulk_created_space_categories': BulkCreatedSpaceCategories(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_space_categories_fields': ExtractedSpaceCategoriesFields(),
                'valid_space_categories_fields': ValidSpaceCategoriesFields(),
            }
        )
        .with_relations(
            {
                'bulk_created': {
                    'bulk_created_space_categories': [
                        'db_connected',
                        'extracted_space_id',
                        {
                            'valid_space_categories_fields': 'extracted_space_categories_fields',
                        },
                    ],
                }
            }
        )
    )


@Resolver('Mutation.bulk_create_space_categories')
@ChainWrapper
async def bulk_create_space_categories(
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
