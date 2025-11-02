"""
backend.apps.tag.mutations.add_new_tag
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.tag.signals.listed import Listed
from backend.apps.tag.stores.created_tag import CreatedTag
from backend.apps.venue_tag.extractors.extracted_tag_fields import (
    ExtractedTagFields,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def add_new_tag_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'created_tag': CreatedTag(),
                'db_connected': DBConnector(connection),
                'extracted_tag_fields': ExtractedTagFields(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'created_tag': [
                        'db_connected',
                        'extracted_tag_fields',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.add_new_tag')
@ChainWrapper
async def add_new_tag(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation to add new tag to the system.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await add_new_tag_flow(conn).resolved(intro)
    return outro.response
